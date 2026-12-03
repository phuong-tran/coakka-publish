import CoAkkaHttp
import Dispatch
import Foundation
import Glibc
import Synchronization

enum BenchmarkError: Error {
    case usage
    case response(CoreStatus)
    case drain(DrainState, CoreStatus)
}

guard CommandLine.arguments.count == 2,
      let port = UInt16(CommandLine.arguments[1]), port > 0 else {
    throw BenchmarkError.usage
}

let stopping = Atomic<Bool>(false)
signal(SIGTERM, SIG_IGN)
let termination = DispatchSource.makeSignalSource(signal: SIGTERM)
// Dispatch delivers termination on a worker, outside the main actor.
termination.setEventHandler { @Sendable in
    stopping.store(true, ordering: .relaxed)
}
termination.resume()
defer { termination.cancel() }

let binding: UInt64 = 1
let listener = HttpListener.standalone(protocol: .http11, address: "127.0.0.1", port: port)
let route = HttpRoute(routeID: 1, bindingID: binding, method: "GET", pattern: "/fixed")
let service = try HttpService(listener: listener, routes: [route])
defer { try? service.close() }
let body = Array("0123456789abcdef0123456789abcdef".utf8)
let headers = [HttpField("content-type", "application/octet-stream")]

try service.start()
let startup = "coakka-runtime-info=port=\(try service.port)\n"
FileHandle.standardOutput.write(Data(startup.utf8))
while !stopping.load(ordering: .relaxed) {
    guard let event = try service.take(timeoutMilliseconds: 250),
          event.kind == .request, event.bindingID == binding else {
        continue
    }
    let status = try service.respond(to: event.exchange, status: 200, body: body, headers: headers)
    guard status == .ok || status == .staleExchange else {
        throw BenchmarkError.response(status)
    }
}

try service.beginDrain()
let drain = try service.waitDrained(timeoutMilliseconds: 5_000)
try service.stop()
guard drain.state == .complete else {
    throw BenchmarkError.drain(drain.state, drain.status)
}
try service.close()
print("benchmark-shutdown=pass")
