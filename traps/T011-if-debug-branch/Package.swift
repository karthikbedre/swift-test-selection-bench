// swift-tools-version: 5.9
// Trap T011: only the DEBUG branch of an #if changes, the branch a test build compiles. See trap.json.
import PackageDescription

let package = Package(
    name: "T011",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
