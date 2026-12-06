// swift-tools-version: 5.9
// Trap T020: a public typealias in Core is pointed at a different type, and code in another module that uses the alias changes behaviour. See trap.json.
import PackageDescription

let package = Package(
    name: "T020",
    platforms: [.macOS(.v14)],
    targets: [
        .target(name: "Core"),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
