// swift-tools-version: 5.9
// Trap T012: a change in Core reaches Feature only through an umbrella module that re-exports Core. See trap.json.
import PackageDescription

let package = Package(
    name: "T012",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Umbrella", dependencies: ["Core"]),
        .target(name: "Feature", dependencies: ["Umbrella"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
