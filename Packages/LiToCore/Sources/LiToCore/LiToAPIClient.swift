import Foundation

public struct LiToLocalSession: Codable, Equatable, Sendable {
    public var ok: Bool
    public var service: String
    public var node: String
    public var apiVersion: String
    public var baseURL: String
    public var token: String
    public var tokenPath: String
    public var artifactRoot: String

    enum CodingKeys: String, CodingKey {
        case ok
        case service
        case node
        case apiVersion = "api_version"
        case baseURL = "base_url"
        case token
        case tokenPath = "token_path"
        case artifactRoot = "artifact_root"
    }
}

public struct LiToAPIClient: Sendable {
    public var baseURL: URL

    public init(baseURL: URL = URL(string: "http://127.0.0.1:8759")!) {
        self.baseURL = baseURL
    }

    public func localSession() async throws -> LiToLocalSession {
        let url = baseURL.appending(path: "local/session")
        let (data, response) = try await URLSession.shared.data(from: url)
        try validate(response: response, data: data)
        return try JSONDecoder().decode(LiToLocalSession.self, from: data)
    }

    public func submitGenerate(
        _ envelope: LiToCommandEnvelope<LiToGeneratePayload>,
        token: String
    ) async throws -> [String: Any] {
        let url = baseURL.appending(path: "v1/commands")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(envelope)
        let (data, response) = try await URLSession.shared.data(for: request)
        try validate(response: response, data: data)
        return try JSONSerialization.jsonObject(with: data) as? [String: Any] ?? [:]
    }

    private func validate(response: URLResponse, data: Data) throws {
        guard let http = response as? HTTPURLResponse else { return }
        guard (200..<300).contains(http.statusCode) else {
            let message = String(data: data, encoding: .utf8) ?? "HTTP \(http.statusCode)"
            throw NSError(domain: "LiToAPIClient", code: http.statusCode, userInfo: [NSLocalizedDescriptionKey: message])
        }
    }
}
