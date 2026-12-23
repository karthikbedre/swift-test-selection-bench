// swift-tools-version: 5.9
// Trap T007: a result builder's buildBlock changes, and a DSL block in another module that never names it changes output. See trap.json.
import PackageDescription

let package = Package(
    name: "T007",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
