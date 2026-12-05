// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "WindowNest",
    platforms: [.macOS(.v14)],
    products: [
        .executable(name: "WindowNest", targets: ["WindowNest"]),
        .library(name: "WindowNestCore", targets: ["WindowNestCore"]),
    ],
    dependencies: [
        .package(name: "Telemetry", path: "Vendor/telemetry/sdk/swift"),
    ],
    targets: [
        .target(name: "WindowNestCore"),
        .executableTarget(
            name: "WindowNest",
            dependencies: ["WindowNestCore", .product(name: "Telemetry", package: "Telemetry")]
        ),
        .testTarget(name: "WindowNestCoreTests", dependencies: ["WindowNestCore"]),
        .testTarget(name: "WindowNestTests", dependencies: ["WindowNest", "WindowNestCore"]),
    ]
)
