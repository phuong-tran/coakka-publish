// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "HummingbirdFixedResponse",
    dependencies: [
        .package(url: "https://github.com/hummingbird-project/hummingbird.git", exact: "2.29.0")
    ],
    targets: [
        .executableTarget(name: "Server", dependencies: [
            .product(name: "Hummingbird", package: "hummingbird")
        ])
    ]
)
