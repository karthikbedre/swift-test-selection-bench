// swift-tools-version: 5.9
// Trap T006: a property wrapper's setter changes, and a type in another module that applies the wrapper changes behaviour. See trap.json.
import PackageDescription

let package = Package(
    name: "T006",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
