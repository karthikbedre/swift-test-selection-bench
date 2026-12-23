// swift-tools-version: 5.9
// Trap T017: a blank line is added above a #line capture in Core, a formatting-only edit that changes a value another module reads. See trap.json.
import PackageDescription

let package = Package(
    name: "T017",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
