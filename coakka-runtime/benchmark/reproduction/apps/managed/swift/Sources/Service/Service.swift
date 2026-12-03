import CoAkkaRuntime
import Foundation

@main struct Service {
    static func emit(_ value: [String: Any]) throws {
        let bytes = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
        FileHandle.standardOutput.write(bytes + Data([10]))
    }

    static func main() throws {
        let args = CommandLine.arguments
        guard args.count == 3, let port = UInt16(args[1]), let size = Int(args[2]),
              port > 0, size > 0, size <= 1_048_576 else {
            throw RuntimeError.invalidArgument("service requires port and bounded reply size")
        }
        let identity = try verifyIdentity()
        // Immutable application response. Ordinary connector ownership copies remain.
        // No comparison, hash, counter or control work in the handler.
        let response = Data(repeating: 0x78, count: size)
        let server = try RuntimeHost.start(ConnectorStartSpec(
            systemName: "benchmark-service", nodeID: "benchmark-service", queueCapacity: 256,
            routes: [.local("svc.echo", port: port)],
            network: .networkNode(bindHost: "127.0.0.1", bindPort: port,
                advertiseHost: "127.0.0.1", advertisePort: port)))
        defer { try? server.close() }
        try server.registerPayloadHandler("svc.echo") { _ in response }
        let startup = try server.startupConfig(), info = try server.runtimeInfo()
        guard info.gitCommit == "16bdd692faf918d1a959c073ad20318392659f4b", info.featureFlags == 67108799,
              startup.execution.requestedPolicy == 0, startup.execution.selectedCpuID0 == 0,
              startup.execution.selectedCpuID1 == 1, startup.connection.mode == .multiplexing,
              startup.connection.explicitlyConfiguredFields == 0, startup.strictNoDrop,
              !startup.monitorEnabled, !startup.io.requested, !startup.io.effective else {
            throw RuntimeError.contractViolation("Core accepted startup facts differ")
        }
        try emit(["control_schema": 1, "phase": "ready", "port": Int(port), "identity": identity,
            "startup": ["execution": ["selectedCpuIds": [startup.execution.selectedCpuID0, startup.execution.selectedCpuID1]],
                        "connectionMode": startup.connection.mode.rawValue, "monitor": startup.monitorEnabled]])
        guard readLine() == "stop" else { throw RuntimeError.contractViolation("service stop required") }
        let stats = server.clientStats(), start = DispatchTime.now().uptimeNanoseconds
        try server.close()
        try emit(["control_schema": 1, "phase": "stopped", "delivered": stats.deliveredRequests,
                  "closeMs": Double(DispatchTime.now().uptimeNanoseconds - start) / 1e6])
    }
}
