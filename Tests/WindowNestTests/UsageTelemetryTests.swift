import Foundation
import Testing
@testable import WindowNest

@Suite @MainActor
struct UsageTelemetryTests {
    @Test func enablingUsesOnlyTheSharedCollectorConfig() throws {
        let files = FileManager.default
        let home = files.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? files.removeItem(at: home) }
        let legacy = home.appendingPathComponent("Library/Application Support/telemetry/collector.json")
        let config = home.appendingPathComponent(".config/yororaji/telemetry/collector.json")
        let identity = Data(#"{"device_id":"test-device","distinct_id":"test-user"}"#.utf8)
        try files.createDirectory(at: legacy.deletingLastPathComponent(), withIntermediateDirectories: true)
        try identity.write(to: legacy)

        let telemetry = UsageTelemetry(appVersion: "1.0.0", homeDirectory: home)
        telemetry.setEnabled(true)
        #expect(!telemetry.hasClient)

        try files.createDirectory(at: config.deletingLastPathComponent(), withIntermediateDirectories: true)
        for invalid in ["{", #"{"device_id":"test-device"}"#] {
            try Data(invalid.utf8).write(to: config)
            telemetry.setEnabled(true)
            #expect(!telemetry.hasClient)
        }

        try files.removeItem(at: legacy)
        try identity.write(to: config)
        telemetry.setEnabled(false)
        #expect(!telemetry.hasClient)
        telemetry.setEnabled(true)
        #expect(telemetry.hasClient)
    }
}
