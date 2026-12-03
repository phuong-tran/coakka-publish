// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "CoAkkaFixedResponse",
    dependencies: [
        .package(url: "https://github.com/phuong-tran/coakka-http-runtime-swift.git", exact: "2.3.1")
    ],
    targets: [
        .executableTarget(name: "Server", dependencies: [
            .product(name: "CoAkkaHttp", package: "coakka-http-runtime-swift")
        ])
    ]
)
