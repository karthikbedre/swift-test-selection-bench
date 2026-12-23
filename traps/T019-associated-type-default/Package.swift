// swift-tools-version: 5.9
// Trap T019: the default of an associated type changes, and a conformer in another module that relied on it changes behaviour. See trap.json.
import PackageDescription

let package = Package(
    name: "T019",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
