// swift-tools-version: 5.9
// Trap T014: a new enum case reaches a switch in another module through its @unknown default. See trap.json.
import PackageDescription

let package = Package(
    name: "T014",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
