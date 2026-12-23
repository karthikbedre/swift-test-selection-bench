// swift-tools-version: 5.9
// Trap T018: the dynamic-member subscript of Core changes, and a property access in another module that never names it changes value. See trap.json.
import PackageDescription

let package = Package(
    name: "T018",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
