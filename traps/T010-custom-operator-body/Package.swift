// swift-tools-version: 5.9
// Trap T010: the body of a custom operator changes, and an expression in another module that uses the operator changes value. See trap.json.
import PackageDescription

let package = Package(
    name: "T010",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
