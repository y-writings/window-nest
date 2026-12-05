#if os(macOS)
import AppKit
import Combine
import SwiftUI

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    let settings = ShortcutSettings()
    let telemetry = UsageTelemetry.live()
    private let windowSystem = MacWindowSystem()
    private var shortcut: GlobalShortcut?
    private var panel: OverlayPanelController?
    private var telemetryPreferenceObserver: AnyCancellable?

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.accessory)
        installShortcut()
        NotificationCenter.default.addObserver(forName: .shortcutDidChange, object: nil, queue: .main) { [weak self] _ in
            MainActor.assumeIsolated { self?.installShortcut() }
        }
        telemetryPreferenceObserver = settings.$telemetryEnabled.sink { [telemetry] enabled in
            telemetry.setEnabled(enabled)
        }
        telemetry.record(.appLaunched)
    }

    private func installShortcut() {
        shortcut = nil
        shortcut = GlobalShortcut(keyCode: settings.keyCode, modifiers: settings.modifiers) { [weak self] in
            self?.showOverlay()
        }
    }

    func showOverlay() {
        if panel == nil {
            let controller = OverlayPanelController(windowSystem: windowSystem, settings: settings)
            controller.model.recordTelemetry = telemetry.record
            panel = controller
        }
        panel?.present()
    }
}
#endif
