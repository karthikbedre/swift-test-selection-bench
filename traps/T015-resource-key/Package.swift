// swift-tools-version: 5.9
// Trap T015: a value in a resource file of Core changes, read at run time through Bundle.module. See trap.json.
import PackageDescription

let package = Package(
    name: "T015",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core", resources: [.copy("Resources/strings.json")]),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
