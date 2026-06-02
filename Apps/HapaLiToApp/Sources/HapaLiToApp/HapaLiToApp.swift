import SwiftUI
import UniformTypeIdentifiers
import LiToCore

enum Mode: String, CaseIterable, Identifiable {
    case browse = "Browse"
    case forge = "Forge"
    case navigate = "Navigate"
    case compose = "Compose"

    var id: String { rawValue }
}

@main
struct HapaLiToApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
                .frame(minWidth: 1080, minHeight: 720)
        }
    }
}

struct ContentView: View {
    @State private var mode: Mode = .forge
    @State private var outputFormat: LiToOutputFormat = .ply
    @State private var quality: LiToQuality = .standard
    @State private var selectedPaths: [String] = []
    @State private var statusText = "offline"
    @State private var token: String = ""
    @State private var isPickingInputs = false
    private let client = LiToAPIClient()

    var body: some View {
        HStack(spacing: 0) {
            sidebar
            Divider().overlay(.cyan.opacity(0.25))
            mainSurface
        }
        .background(Color(red: 0.01, green: 0.02, blue: 0.05))
        .foregroundStyle(.white)
        .task { await refreshSession() }
        .fileImporter(
            isPresented: $isPickingInputs,
            allowedContentTypes: [.image, .folder],
            allowsMultipleSelection: true
        ) { result in
            switch result {
            case .success(let urls):
                selectedPaths = urls.map(\.path)
            case .failure(let error):
                statusText = error.localizedDescription
            }
        }
    }

    private var sidebar: some View {
        VStack(alignment: .leading, spacing: 14) {
            VStack(alignment: .leading, spacing: 4) {
                Text(".hapaLiTo")
                    .font(.system(size: 22, weight: .bold, design: .monospaced))
                Text("IMAGE TO 3D NODE")
                    .font(.system(size: 11, weight: .semibold, design: .monospaced))
                    .foregroundStyle(.cyan)
            }

            Picker("Mode", selection: $mode) {
                ForEach(Mode.allCases) { mode in
                    Text(mode.rawValue).tag(mode)
                }
            }
            .pickerStyle(.segmented)

            VStack(alignment: .leading, spacing: 8) {
                Text("STATUS")
                    .font(.system(size: 10, weight: .bold, design: .monospaced))
                    .foregroundStyle(.secondary)
                Label(statusText.uppercased(), systemImage: "circle.fill")
                    .foregroundStyle(statusText == "online" ? .green : .orange)
                    .font(.system(size: 12, weight: .semibold, design: .monospaced))
            }

            Spacer()
        }
        .padding(18)
        .frame(width: 260)
        .background(Color(red: 0.02, green: 0.04, blue: 0.08))
    }

    @ViewBuilder
    private var mainSurface: some View {
        switch mode {
        case .browse:
            placeholder(title: "Generated Assets", systemImage: "square.grid.2x2", detail: "Gallery binds to /v1/assets.")
        case .forge:
            forgeView
        case .navigate:
            placeholder(title: "3D Preview", systemImage: "cube.transparent", detail: "Native Metal splat viewer lands here.")
        case .compose:
            placeholder(title: "Batch Compose", systemImage: "arrow.triangle.branch", detail: "Pipeline export and Hypercore card handoff.")
        }
    }

    private var forgeView: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text("Forge")
                .font(.system(size: 28, weight: .bold, design: .monospaced))

            HStack(spacing: 14) {
                Picker("Format", selection: $outputFormat) {
                    ForEach(LiToOutputFormat.allCases, id: \.self) { format in
                        Text(format.rawValue.uppercased()).tag(format)
                    }
                }
                .pickerStyle(.segmented)

                Picker("Quality", selection: $quality) {
                    ForEach(LiToQuality.allCases, id: \.self) { quality in
                        Text(quality.rawValue.capitalized).tag(quality)
                    }
                }
                .pickerStyle(.segmented)
            }

            HStack(spacing: 12) {
                Button {
                    isPickingInputs = true
                } label: {
                    Label("Select Inputs", systemImage: "folder")
                }
                .buttonStyle(.bordered)

                Text("\(selectedPaths.count) selected")
                    .font(.system(size: 12, weight: .semibold, design: .monospaced))
                    .foregroundStyle(.secondary)
            }

            Button {
                Task { await queueGeneration() }
            } label: {
                Label("Queue Generation", systemImage: "play.fill")
                    .frame(maxWidth: 220)
            }
            .buttonStyle(.borderedProminent)
            .disabled(selectedPaths.isEmpty)

            RoundedRectangle(cornerRadius: 8)
                .strokeBorder(.cyan.opacity(0.35), style: StrokeStyle(lineWidth: 1, dash: [6, 6]))
                .background(Color.white.opacity(0.035))
                .overlay {
                    VStack(spacing: 10) {
                        Image(systemName: "photo.on.rectangle.angled")
                            .font(.system(size: 42))
                            .foregroundStyle(.cyan)
                        Text("Drop images or folders")
                            .font(.system(size: 16, weight: .semibold, design: .monospaced))
                        Text("The command spine accepts files and folders as input_paths.")
                            .font(.system(size: 12, design: .monospaced))
                            .foregroundStyle(.secondary)
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
        .padding(24)
    }

    private func refreshSession() async {
        do {
            let session = try await client.localSession()
            token = session.token
            statusText = session.ok ? "online" : "offline"
        } catch {
            statusText = "offline"
        }
    }

    private func queueGeneration() async {
        do {
            if token.isEmpty {
                await refreshSession()
            }
            let envelope = LiToCommandEnvelope<LiToGeneratePayload>.generateAsset(
                inputPaths: selectedPaths,
                outputFormat: outputFormat,
                quality: quality
            )
            let response = try await client.submitGenerate(envelope, token: token)
            let tasks = response["tasks"] as? [[String: Any]] ?? []
            statusText = tasks.isEmpty ? "queued" : "queued \(tasks.count)"
        } catch {
            statusText = error.localizedDescription
        }
    }

    private func placeholder(title: String, systemImage: String, detail: String) -> some View {
        VStack(alignment: .leading, spacing: 16) {
            Label(title, systemImage: systemImage)
                .font(.system(size: 28, weight: .bold, design: .monospaced))
            Text(detail)
                .font(.system(size: 13, design: .monospaced))
                .foregroundStyle(.secondary)
            Spacer()
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .padding(24)
    }
}
