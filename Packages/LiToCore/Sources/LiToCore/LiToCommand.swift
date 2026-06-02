import Foundation

public enum LiToMode: String, Codable, CaseIterable, Sendable {
    case browse
    case forge
    case navigate
    case compose
}

public enum LiToOutputFormat: String, Codable, CaseIterable, Sendable {
    case ply
    case spz
    case glb
    case obj
}

public enum LiToQuality: String, Codable, CaseIterable, Sendable {
    case standard
    case high
}

public struct LiToGeneratePayload: Codable, Equatable, Sendable {
    public var inputPaths: [String]
    public var outputFormat: LiToOutputFormat
    public var quality: LiToQuality
    public var mintAsCard: Bool
    public var queue: Bool
    public var engine: String?

    public init(
        inputPaths: [String],
        outputFormat: LiToOutputFormat = .ply,
        quality: LiToQuality = .standard,
        mintAsCard: Bool = true,
        queue: Bool = true,
        engine: String? = nil
    ) {
        self.inputPaths = inputPaths
        self.outputFormat = outputFormat
        self.quality = quality
        self.mintAsCard = mintAsCard
        self.queue = queue
        self.engine = engine
    }

    enum CodingKeys: String, CodingKey {
        case inputPaths = "input_paths"
        case outputFormat = "output_format"
        case quality
        case mintAsCard = "mint_as_card"
        case queue
        case engine
    }
}

public struct LiToCommandEnvelope<Payload: Codable & Equatable & Sendable>: Codable, Equatable, Sendable {
    public var apiVersion: String
    public var commandID: String
    public var actor: String
    public var command: String
    public var mode: LiToMode
    public var payload: Payload
    public var provenance: [String: String]
    public var options: [String: String]

    public init(
        command: String,
        payload: Payload,
        actor: String = "swiftui:hapa-lito",
        mode: LiToMode = .forge,
        provenance: [String: String] = ["surface": "swiftui"],
        options: [String: String] = [:],
        commandID: String = UUID().uuidString
    ) {
        self.apiVersion = "1.0"
        self.commandID = commandID
        self.actor = actor
        self.command = command
        self.mode = mode
        self.payload = payload
        self.provenance = provenance
        self.options = options
    }

    enum CodingKeys: String, CodingKey {
        case apiVersion = "api_version"
        case commandID = "command_id"
        case actor
        case command
        case mode
        case payload
        case provenance
        case options
    }
}

public extension LiToCommandEnvelope where Payload == LiToGeneratePayload {
    static func generateAsset(inputPaths: [String], outputFormat: LiToOutputFormat = .ply, quality: LiToQuality = .standard) -> Self {
        .init(
            command: "generate.3d_asset",
            payload: LiToGeneratePayload(inputPaths: inputPaths, outputFormat: outputFormat, quality: quality)
        )
    }
}
