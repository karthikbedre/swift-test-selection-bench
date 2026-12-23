// swift-tools-version: 5.9
// Trap T009: a freestanding macro's implementation changes the expression it expands to in another module. See trap.json.
import PackageDescription
import CompilerPluginSupport

let package = Package(
    name: "T009",
    platforms: [.macOS(.v14)],
    dependencies: [.package(url: "https://github.com/swiftlang/swift-syntax", "602.0.0"..<"700.0.0")],
    targets: [
        .target(name: "Core", dependencies: ["CoreMacros"]),
        .macro(name: "CoreMacros", dependencies: [
            .product(name: "SwiftSyntaxMacros", package: "swift-syntax"),
            .product(name: "SwiftCompilerPlugin", package: "swift-syntax"),
        ]),
        .target(name: "Feature", dependencies: ["Core"]),
        .target(name: "Reports", dependencies: ["Core"]),
        .testTarget(name: "FeatureTests", dependencies: ["Feature"]),
        .testTarget(name: "ReportsTests", dependencies: ["Reports"]),
    ]
)
