// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "RuntimeBenchmarkService",
    dependencies: [
        .package(url: "https://github.com/phuong-tran/coakka-runtime-swift.git", exact: "3.3.1")
    ],
    targets: [
        .executableTarget(name: "Service", dependencies: [
            .product(name: "CoAkkaRuntime", package: "coakka-runtime-swift")
        ])
    ]
)
