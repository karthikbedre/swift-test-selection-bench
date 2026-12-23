// swift-tools-version: 5.9
// Trap T005: a new constrained protocol-extension member becomes the witness a conformer in another module relied on the plain default for. See trap.json.
import PackageDescription

let package = Package(
    name: "T005",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
