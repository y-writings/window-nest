import Foundation
import Telemetry

@MainActor
final class UsageTelemetry {
    enum Event {
        case appLaunched
        case panelShown
        case windowActivated(durationMilliseconds: Int)

        func send(using client: TelemetryClient) async {
            switch self {
            case .appLaunched:
                await client.track("app_launched")
            case .panelShown:
                await client.track("screen_viewed", properties: ["screen": .label("switcher_panel")])
            case let .windowActivated(durationMilliseconds):
                await client.track("workflow_completed", properties: [
                    "workflow": .label("window_selection"),
                    "duration_ms": .integer(durationMilliseconds),
                ])
            }
        }
    }

    private struct CollectorIdentity: Decodable {
        let deviceID: String
        let distinctID: String

        enum CodingKeys: String, CodingKey {
            case deviceID = "device_id"
            case distinctID = "distinct_id"
        }
    }

    private let appVersion: String?
    private let collectorConfig: URL?
    private var enabled = false
    private var client: TelemetryClient?
    private var submissions: [UUID: Task<Void, Never>] = [:]

    var isAvailable: Bool { appVersion != nil }

    init(appVersion: String?, collectorConfig: URL?) {
        self.appVersion = appVersion
        self.collectorConfig = collectorConfig
    }

    static func live() -> UsageTelemetry {
        #if os(macOS) && !DEBUG
        let bundle = Bundle.main
        if bundle.bundleIdentifier == "dev.ywritings.WindowNest" {
            let version = bundle.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String
            let config = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)
                .first?.appendingPathComponent("telemetry").appendingPathComponent("collector.json")
            return UsageTelemetry(appVersion: version, collectorConfig: config)
        }
        #endif
        return UsageTelemetry(appVersion: nil, collectorConfig: nil)
    }

    func setEnabled(_ enabled: Bool) {
        self.enabled = enabled
        guard enabled else {
            for submission in submissions.values { submission.cancel() }
            submissions.removeAll()
            return
        }
        // Keep the same SDK session across preference changes during this launch.
        guard client == nil, let appVersion, let collectorConfig,
              let data = try? Data(contentsOf: collectorConfig),
              let identity = try? JSONDecoder().decode(CollectorIdentity.self, from: data) else { return }
        client = TelemetryClient(
            appID: "window-nest", appVersion: appVersion, appType: "gui",
            deviceID: identity.deviceID, distinctID: identity.distinctID, enabled: true
        )
    }

    func record(_ event: Event) {
        guard enabled, let client else { return }
        let id = UUID()
        submissions[id] = Task { [weak self] in
            defer { self?.submissions[id] = nil }
            guard !Task.isCancelled else { return }
            await event.send(using: client)
        }
    }
}
