// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "HapaLiToApp",
    platforms: [.macOS(.v14)],
    dependencies: [
        .package(path: "../../Packages/LiToCore")
    ],
    targets: [
        .executableTarget(
            name: "HapaLiToApp",
            dependencies: ["LiToCore"]
        )
    ]
)
