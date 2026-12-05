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
        .package(
            url: "https://github.com/y-writings/telemetry.git",
            revision: "e2a693544d12f50022f2a7893288350e4f6b3a92"
        ),
    ],
    targets: [
        .target(name: "WindowNestCore"),
        .executableTarget(
            name: "WindowNest",
            dependencies: ["WindowNestCore", .product(name: "Telemetry", package: "telemetry")]
        ),
        .testTarget(name: "WindowNestCoreTests", dependencies: ["WindowNestCore"]),
        .testTarget(name: "WindowNestTests", dependencies: ["WindowNest", "WindowNestCore"]),
    ]
)
