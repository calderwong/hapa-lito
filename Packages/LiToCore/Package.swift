// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "LiToCore",
    platforms: [.macOS(.v14)],
    products: [
        .library(name: "LiToCore", targets: ["LiToCore"]),
        .executable(name: "LiToCoreSchemaCheck", targets: ["LiToCoreSchemaCheck"])
    ],
    targets: [
        .target(name: "LiToCore"),
        .executableTarget(name: "LiToCoreSchemaCheck", dependencies: ["LiToCore"])
    ]
)
