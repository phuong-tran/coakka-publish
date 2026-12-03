import Foundation
import Vapor

@main
struct Server {
    static func main() async throws {
        guard CommandLine.arguments.count == 2,
              let port = UInt16(CommandLine.arguments[1]), port > 0 else {
            throw Abort(.badRequest, reason: "Usage: Server <loopback port>")
        }

        // Bootstrap only the HTTP application. The route reuses immutable bytes.
        var environment = Environment.production
        environment.arguments = [CommandLine.arguments[0], "serve"]
        let app = try await Application.make(environment)
        app.logger.logLevel = .error
        app.http.server.configuration.hostname = "127.0.0.1"
        app.http.server.configuration.port = Int(port)
        app.http.server.configuration.supportVersions = [.one]
        let body = Response.Body(data: Data("0123456789abcdef0123456789abcdef".utf8))
        app.get("fixed") { _ in
            Response(status: .ok,
                     headers: ["content-type": "application/octet-stream"],
                     body: body)
        }
        do {
            try await app.execute()
        } catch {
            try await app.asyncShutdown()
            throw error
        }
        try await app.asyncShutdown()
        print("benchmark-shutdown=pass")
    }
}
