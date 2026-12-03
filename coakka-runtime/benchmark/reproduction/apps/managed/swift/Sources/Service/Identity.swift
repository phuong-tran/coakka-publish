import CoAkkaRuntime
import Foundation

// Cold admission before the load driver connects. Never called from a message callback.
func verifyIdentity() throws -> [String: Any] {
    let environment = ProcessInfo.processInfo.environment
    guard environment["COAKKA_RUNTIME_LIB"] == nil,
          environment["COAKKA_RUNTIME_NATIVE_PATH"] == nil else {
        throw RuntimeError.contractViolation("installed qualification requires ordinary bundled loading")
    }
    let capabilities = try RuntimeHost.readRuntimeCapabilities()
    guard capabilities.effectiveCapabilities.rawValue == 223 else {
        throw RuntimeError.contractViolation("full Core capabilities required")
    }
    let images: [String] = try String(contentsOfFile: "/proc/self/maps", encoding: .utf8)
        .split(separator: "\n").compactMap { line in
            let fields = line.split(separator: " ", maxSplits: 5, omittingEmptySubsequences: true)
            guard fields.count == 6 else { return nil }
            let path = fields[5].trimmingCharacters(in: .whitespaces)
            return path.hasPrefix("/") ? path : nil
        }
    let core = Set(images.filter { URL(fileURLWithPath: $0).lastPathComponent.hasPrefix("libcoakka_runtime_v2.") })
    let module = Set(images.filter { URL(fileURLWithPath: $0).lastPathComponent.hasPrefix("libCoAkkaRuntime.") })
    guard core.count == 1, module.count == 1, let corePath = core.first, let modulePath = module.first else {
        throw RuntimeError.contractViolation("one actually mapped Core and Swift module required")
    }
    func hash(_ path: String) throws -> String {
        try FileLane.sha256(path: path).sha256.map { String(format: "%02x", $0) }.joined()
    }
    let executable = URL(fileURLWithPath: CommandLine.arguments[0]).standardizedFileURL.path
    let coreHash = try hash(corePath), moduleHash = try hash(modulePath), executableHash = try hash(executable)
    guard coreHash == environment["QUAL_CORE_SHA256"], moduleHash == environment["QUAL_MODULE_SHA256"],
          executableHash == environment["QUAL_BINARY_SHA256"],
          let receipt = environment["QUAL_IDENTITY_RECEIPT"] else {
        throw RuntimeError.contractViolation("actual image/executable digest differs")
    }
    let result: [String: Any] = ["native_path": corePath, "native_sha256": coreHash,
        "module_path": modulePath, "module_sha256": moduleHash,
        "executable_path": executable, "executable_sha256": executableHash,
        "package_revision": "25274e03986f52cea1232b3954943b2ee5cd5a83"]
    try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys]).write(to: URL(fileURLWithPath: receipt))
    return result
}
