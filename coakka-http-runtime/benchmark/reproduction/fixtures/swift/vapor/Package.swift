// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "VaporFixedResponse",
    dependencies: [
        .package(url: "https://github.com/vapor/vapor.git", exact: "4.122.4")
    ],
    targets: [
        .executableTarget(name: "Server", dependencies: [
            .product(name: "Vapor", package: "vapor")
        ])
    ]
)
