import Hummingbird

enum BenchmarkError: Error {
    case usage
}

guard CommandLine.arguments.count == 2,
      let port = UInt16(CommandLine.arguments[1]), port > 0 else {
    throw BenchmarkError.usage
}
let body = Array("0123456789abcdef0123456789abcdef".utf8)
let router = Router()
router.get("fixed") { _, _ -> Response in
    Response(status: .ok, headers: [.contentType: "application/octet-stream"],
             body: .init(byteBuffer: .init(bytes: body)))
}
let app = Application(router: router, configuration: .init(
    address: .hostname("127.0.0.1", port: Int(port))
))
try await app.runService()
print("benchmark-shutdown=pass")
