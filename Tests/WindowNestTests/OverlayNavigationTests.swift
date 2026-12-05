#if os(macOS)
import AppKit
import Carbon
import Foundation
import Testing
import WindowNestCore
@testable import WindowNest

@Suite @MainActor
struct OverlayNavigationTests {
    private let singleWindowApp = ApplicationItem(id: 1, name: "Single", windows: [
        WindowItem(id: WindowID(processIdentifier: 1, windowNumber: 1), title: "Only window"),
    ])
    private let multipleWindowApp = ApplicationItem(id: 2, name: "Multiple", windows: [
        WindowItem(id: WindowID(processIdentifier: 2, windowNumber: 1), title: "First window"),
        WindowItem(id: WindowID(processIdentifier: 2, windowNumber: 2), title: "Second window"),
    ])

    private func key(_ characters: String, code: Int, modifiers: NSEvent.ModifierFlags = [],
                     at timestamp: TimeInterval = 0, repeat isRepeat: Bool = false) throws -> NSEvent {
        try #require(NSEvent.keyEvent(with: .keyDown, location: .zero,
            modifierFlags: modifiers, timestamp: timestamp, windowNumber: 0, context: nil,
            characters: characters, charactersIgnoringModifiers: characters, isARepeat: isRepeat, keyCode: UInt16(code)))
    }

    private func makeController(
        bindings: NavigationBindings,
        activateWindow: @escaping @MainActor (WindowID) async -> MacWindowSystem.ActivationResult = { _ in
            Issue.record("Unexpected window activation")
            return .failed("Unexpected window activation")
        }
    ) throws -> OverlayPanelController {
        let suite = "WindowNestOverlayNavigationTests-\(UUID())"
        let defaults = try #require(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        try NavigationBindingsStore(defaults: defaults).save(bindings)
        let settings = ShortcutSettings(defaults: defaults, keyForVirtualKeyCode: { _ in "w" })
        let snapshot = MacWindowSystem.Snapshot(applications: [singleWindowApp, multipleWindowApp],
            icons: [:], permission: .ready, runningApplications: [:])
        let model = OverlayModel(system: MacWindowSystem(), loadSnapshot: { _ in snapshot },
            loadThumbnail: { _ in nil }, activateWindow: activateWindow)
        let controller = OverlayPanelController(model: model, settings: settings)
        model.state.replaceApplications(snapshot.applications)
        return controller
    }

    @Test(.timeLimit(.minutes(1)), arguments: [NavigationBindings.standard, .vim])
    func savedPresetNavigatesFromKeyEventsToWindowSelection(bindings: NavigationBindings) async throws {
        var activatedWindows: [WindowID] = []
        let controller = try makeController(bindings: bindings) { id in
            activatedWindows.append(id)
            return .activated
        }
        let model = controller.model
        var activationDurations: [Int] = []
        model.recordTelemetry = { event in
            if case let .windowActivated(durationMilliseconds) = event {
                activationDurations.append(durationMilliseconds)
            }
        }
        let (dismissals, dismiss) = AsyncStream<Void>.makeStream()
        defer { dismiss.finish() }
        var dismissalCount = 0
        model.dismiss = {
            dismissalCount += 1
            dismiss.yield(())
        }

        let useVim = bindings == .vim
        let right = try useVim ? key("l", code: kVK_ANSI_L) : key("\u{f703}", code: kVK_RightArrow)
        let left = try useVim ? key("h", code: kVK_ANSI_H) : key("\u{f702}", code: kVK_LeftArrow)
        let down = try useVim ? key("j", code: kVK_ANSI_J) : key("\u{f701}", code: kVK_DownArrow)
        let escape = try key("\u{1b}", code: kVK_Escape)
        let enter = try key("\r", code: kVK_Return)

        #expect(model.navigationBindings == bindings)
        #expect(model.state.selectedApplication?.id == singleWindowApp.id)
        #expect(controller.handleKeyDown(right, firstResponder: nil) == nil)
        #expect(model.state.selectedApplication?.id == multipleWindowApp.id)
        #expect(controller.handleKeyDown(left, firstResponder: nil) == nil)
        #expect(model.state.selectedApplication?.id == singleWindowApp.id)

        #expect(controller.handleKeyDown(down, firstResponder: nil) == nil)
        #expect(model.state.screen == .applications)
        #expect(model.state.windowsRevealed)
        #expect(model.state.visibleWindows == singleWindowApp.windows)
        #expect(controller.handleKeyDown(escape, firstResponder: nil) == nil)
        #expect(!model.state.windowsRevealed)
        #expect(model.state.visibleWindows.isEmpty)

        #expect(controller.handleKeyDown(right, firstResponder: nil) == nil)
        #expect(controller.handleKeyDown(enter, firstResponder: nil) == nil)
        #expect(model.state.screen == .windows(applicationID: multipleWindowApp.id))
        #expect(model.state.visibleWindows == multipleWindowApp.windows)
        #expect(controller.handleKeyDown(escape, firstResponder: nil) == nil)
        #expect(model.state.screen == .applications)
        #expect(model.state.selectedApplication?.id == multipleWindowApp.id)

        #expect(controller.handleKeyDown(down, firstResponder: nil) == nil)
        #expect(model.state.windowsRevealed)
        #expect(model.state.visibleWindows == multipleWindowApp.windows)
        #expect(model.state.selectedWindowIndex == 0)
        #expect(controller.handleKeyDown(down, firstResponder: nil) == nil)
        #expect(model.state.selectedWindowIndex == 1)
        #expect(dismissalCount == 0)
        #expect(activationDurations.isEmpty)

        #expect(controller.handleKeyDown(enter, firstResponder: nil) == nil)
        var pendingDismissals = dismissals.makeAsyncIterator()
        _ = try #require(await pendingDismissals.next())
        #expect(dismissalCount == 1)
        #expect(activatedWindows == [multipleWindowApp.windows[1].id])
        let duration = try #require(activationDurations.first)
        #expect(activationDurations.count == 1)
        #expect(duration >= 0)
    }

    @Test func savedVimSequenceConsumesPrefixesAndRecoversFromMismatches() throws {
        let controller = try makeController(bindings: .vim)
        let model = controller.model
        var dismissalCount = 0
        model.dismiss = { dismissalCount += 1 }

        let right = try key("l", code: kVK_ANSI_L)
        #expect(controller.handleKeyDown(right, firstResponder: nil) == nil)
        #expect(model.state.selectedApplication?.id == multipleWindowApp.id)
        let secondAppSelected = model.state

        let prefix = try key("g", code: kVK_ANSI_G, at: 1)
        #expect(controller.handleKeyDown(prefix, firstResponder: nil) == nil)
        #expect(model.state == secondAppSelected)
        let mismatch = try key("x", code: kVK_ANSI_X, at: 1.1)
        #expect(controller.handleKeyDown(mismatch, firstResponder: nil) === mismatch)
        #expect(model.state == secondAppSelected)

        let freshPrefix = try key("g", code: kVK_ANSI_G, at: 1.2)
        #expect(controller.handleKeyDown(freshPrefix, firstResponder: nil) == nil)
        #expect(model.state == secondAppSelected)
        let completion = try key("g", code: kVK_ANSI_G, at: 1.3)
        #expect(controller.handleKeyDown(completion, firstResponder: nil) == nil)
        #expect(model.state.selectedApplication?.id == singleWindowApp.id)

        let anotherPrefix = try key("g", code: kVK_ANSI_G, at: 1.4)
        #expect(controller.handleKeyDown(anotherPrefix, firstResponder: nil) == nil)
        let boundMismatch = try key("l", code: kVK_ANSI_L, at: 1.5)
        #expect(controller.handleKeyDown(boundMismatch, firstResponder: nil) == nil)
        #expect(model.state == secondAppSelected)

        let escape = try key("\u{1b}", code: kVK_Escape, at: 1.6)
        #expect(controller.handleKeyDown(escape, firstResponder: nil) == nil)
        #expect(dismissalCount == 1)
    }

    @Test(arguments: [NavigationBindings.standard, .vim])
    func backButtonRestoresApplicationInputMode(bindings: NavigationBindings) {
        let window = WindowItem(id: WindowID(processIdentifier: 1, windowNumber: 1), title: "Window")
        let model = OverlayModel(system: MacWindowSystem())
        model.state = BrowserState(applications: [ApplicationItem(id: 1, name: "App", windows: [window])])
        model.navigationBindings = bindings
        #expect(model.state.handle(.showWindows) == .none)
        model.inputMode = .list
        var resets = 0
        model.resetKeySequence = { resets += 1 }

        model.send(.escape)

        #expect(model.state.screen == .applications)
        #expect(model.inputMode == (bindings.hasAdditionalKeys ? .list : .search))
        #expect(resets == 1)
    }

    @Test func searchTypingTakesPriorityAndDiscardsPendingNavigation() throws {
        let editor = NSTextView()
        var bindings = NavigationBindings.vim
        bindings.assignments[.left, default: []].append(KeySequence([KeyStroke(key: "h", modifiers: .control)]))
        let events = [
            try key("h", code: kVK_ANSI_H),
            try key("G", code: kVK_ANSI_G, modifiers: .shift),
            try key("g", code: kVK_ANSI_G),
            try key("0", code: kVK_ANSI_0),
            try key("1", code: kVK_ANSI_1),
            try key("h", code: kVK_ANSI_H, modifiers: .control),
        ]
        for event in events {
            var matcher = NavigationKeyMatcher(bindings: bindings)
            #expect(matcher.process(KeyStroke(key: "g"), at: 0) == .consumed)
            #expect(OverlayPanelController.match(for: event, screen: .applications,
                firstResponder: editor, matcher: &matcher) == .unhandled)
            #expect(matcher.process(KeyStroke(key: "g"), at: 0.1) == .consumed)
        }
    }

    @Test func builtInNavigationStillWorksWhileSearching() throws {
        let editor = NSTextView()
        var matcher = NavigationKeyMatcher(bindings: .vim)
        let cases: [(NSEvent, NavigationCommand)] = [
            (try key("\u{f702}", code: kVK_LeftArrow), .moveLeft),
            (try key("\u{f703}", code: kVK_RightArrow), .moveRight),
            (try key("\u{f701}", code: kVK_DownArrow), .revealWindows),
            (try key("\u{f700}", code: kVK_UpArrow), .concealWindows),
            (try key("\r", code: kVK_Return), .confirm),
            (try key("\u{1b}", code: kVK_Escape), .escape),
        ]
        for (event, command) in cases {
            #expect(OverlayPanelController.match(for: event, screen: .applications,
                firstResponder: editor, matcher: &matcher) == .command(command))
        }
    }

    @Test(arguments: [BrowserScreen.applications, .windows(applicationID: 1)])
    func downAndVimJRevealWindowsWhileUpAndKStayFree(screen: BrowserScreen) throws {
        var matcher = NavigationKeyMatcher(bindings: .vim)
        #expect(OverlayPanelController.match(for: try key("\u{f701}", code: kVK_DownArrow),
            screen: screen, firstResponder: nil, matcher: &matcher) == .command(.revealWindows))
        #expect(OverlayPanelController.match(for: try key("\u{f700}", code: kVK_UpArrow),
            screen: screen, firstResponder: nil, matcher: &matcher) == .command(.concealWindows))
        #expect(OverlayPanelController.match(for: try key("j", code: kVK_ANSI_J),
            screen: screen, firstResponder: nil, matcher: &matcher) == .command(.revealWindows))
        #expect(OverlayPanelController.match(for: try key("k", code: kVK_ANSI_K),
            screen: screen, firstResponder: nil, matcher: &matcher) == .unhandled)
    }

    @Test func downArrowRevealsWindowsWhileSearchingAndVimJTypes() throws {
        let editor = NSTextView()
        var matcher = NavigationKeyMatcher(bindings: .vim)
        #expect(OverlayPanelController.match(for: try key("\u{f701}", code: kVK_DownArrow),
            screen: .applications, firstResponder: editor, matcher: &matcher) == .command(.revealWindows))
        #expect(OverlayPanelController.match(for: try key("j", code: kVK_ANSI_J),
            screen: .applications, firstResponder: editor, matcher: &matcher) == .unhandled)
        #expect(OverlayPanelController.match(for: try key("j", code: kVK_ANSI_J),
            screen: .applications, firstResponder: nil, matcher: &matcher) == .command(.revealWindows))
    }

    @Test func numbersSelectRevealedWindowsButRemainSearchInputOtherwise() throws {
        var matcher = NavigationKeyMatcher(bindings: .standard)
        let event = try key("1", code: kVK_ANSI_1)
        #expect(OverlayPanelController.match(for: event, screen: .applications,
            firstResponder: nil, windowsRevealed: true, matcher: &matcher) == .command(.chooseNumber(1)))
        #expect(OverlayPanelController.match(for: event, screen: .applications,
            firstResponder: NSTextView(), windowsRevealed: true, matcher: &matcher) == .unhandled)
    }

    @Test func escapeLeavesSearchBeforeClosingWhenAdditionalKeysExist() throws {
        let editor = NSTextView()
        var matcher = NavigationKeyMatcher(bindings: .vim)
        let escape = try key("\u{1b}", code: kVK_Escape)
        #expect(OverlayPanelController.match(for: escape, screen: .applications,
            firstResponder: editor, hasAdditionalKeys: true, matcher: &matcher) == .leaveSearch)
        #expect(OverlayPanelController.match(for: escape, screen: .applications,
            firstResponder: nil, hasAdditionalKeys: true, matcher: &matcher) == .command(.escape))
        #expect(OverlayPanelController.match(for: escape, screen: .applications,
            firstResponder: editor, hasAdditionalKeys: false, matcher: &matcher) == .command(.escape))
    }

    @Test func markedTextKeepsEscapeInsideTheEditor() throws {
        let editor = NSTextView()
        editor.setMarkedText("a", selectedRange: NSRange(location: 1, length: 0),
            replacementRange: NSRange(location: NSNotFound, length: 0))
        var matcher = NavigationKeyMatcher(bindings: .vim)
        #expect(OverlayPanelController.match(for: try key("\u{1b}", code: kVK_Escape),
            screen: .applications, firstResponder: editor, hasAdditionalKeys: true,
            matcher: &matcher) == .unhandled)
    }

    @Test func searchShortcutsWinInApplicationListAndResetSequences() throws {
        var matcher = NavigationKeyMatcher(bindings: .vim)
        #expect(matcher.process(KeyStroke(key: "g"), at: 0) == .consumed)
        #expect(OverlayPanelController.match(for: try key("/", code: kVK_ANSI_Slash),
            screen: .applications, firstResponder: nil, hasAdditionalKeys: true,
            matcher: &matcher) == .startSearch)
        #expect(matcher.process(KeyStroke(key: "g"), at: 0.1) == .consumed)
        #expect(OverlayPanelController.match(for: try key("f", code: kVK_ANSI_F, modifiers: .command),
            screen: .applications, firstResponder: nil, hasAdditionalKeys: true,
            matcher: &matcher) == .startSearch)
        #expect(OverlayPanelController.match(for: try key("/", code: kVK_ANSI_Slash),
            screen: .windows(applicationID: 1), firstResponder: nil,
            hasAdditionalKeys: true, matcher: &matcher) == .unhandled)
    }

    @Test func markedTextKeepsConfirmationAndDiscardsPendingNavigation() throws {
        let editor = NSTextView()
        editor.setMarkedText("a", selectedRange: NSRange(location: 1, length: 0),
            replacementRange: NSRange(location: NSNotFound, length: 0))
        #expect(editor.hasMarkedText())
        var matcher = NavigationKeyMatcher(bindings: .vim)
        #expect(matcher.process(KeyStroke(key: "g"), at: 0) == .consumed)
        let event = try key("\r", code: kVK_Return)
        #expect(OverlayPanelController.match(for: event, screen: .applications,
            firstResponder: editor, matcher: &matcher) == .unhandled)
        #expect(matcher.process(KeyStroke(key: "g"), at: 0.1) == .consumed)
    }

    @Test func destructiveShortcutsUseTranslatedCharactersAndSuppressRepeats() throws {
        var matcher = NavigationKeyMatcher(bindings: .standard)
        let quit = try key("q", code: kVK_ANSI_A, modifiers: .command)
        #expect(OverlayPanelController.match(for: quit, screen: .applications,
            firstResponder: NSTextView(), matcher: &matcher) == .command(.terminateApplication))
        let close = try key("w", code: kVK_ANSI_A, modifiers: .command)
        #expect(OverlayPanelController.match(for: close, screen: .windows(applicationID: 1),
            firstResponder: nil, matcher: &matcher) == .command(.closeWindow))
        let physicalQ = try key("a", code: kVK_ANSI_Q, modifiers: .command)
        #expect(OverlayPanelController.match(for: physicalQ, screen: .applications,
            firstResponder: nil, matcher: &matcher) == .unhandled)
        let physicalW = try key("z", code: kVK_ANSI_W, modifiers: .command)
        #expect(OverlayPanelController.match(for: physicalW, screen: .windows(applicationID: 1),
            firstResponder: nil, matcher: &matcher) == .unhandled)
        let repeated = try key("q", code: kVK_ANSI_A, modifiers: .command, repeat: true)
        #expect(OverlayPanelController.match(for: repeated, screen: .applications,
            firstResponder: nil, matcher: &matcher) == .consumed)
        #expect(OverlayPanelController.match(for: try key("w", code: kVK_ANSI_A, modifiers: .command, repeat: true),
            screen: .windows(applicationID: 1), firstResponder: nil, matcher: &matcher) == .consumed)
    }

    @Test func markedTextConsumesDestructiveShortcutsButPassesIMEConfirmation() throws {
        let editor = NSTextView()
        editor.setMarkedText("a", selectedRange: NSRange(location: 1, length: 0),
            replacementRange: NSRange(location: NSNotFound, length: 0))
        #expect(editor.hasMarkedText())
        var matcher = NavigationKeyMatcher(bindings: .standard)
        for event in [try key("q", code: kVK_ANSI_A, modifiers: .command),
                      try key("w", code: kVK_ANSI_A, modifiers: .command),
                      try key("q", code: kVK_ANSI_A, modifiers: .command, repeat: true)] {
            #expect(OverlayPanelController.match(for: event, screen: .applications,
                firstResponder: editor, matcher: &matcher) == .consumed)
        }
        #expect(OverlayPanelController.match(for: try key("\r", code: kVK_Return, modifiers: .command),
            screen: .applications, firstResponder: editor, matcher: &matcher) == .unhandled)
    }

    @Test func commandReturnOpensNestOnceForMainAndKeypadReturn() throws {
        var matcher = NavigationKeyMatcher(bindings: .standard)
        for code in [kVK_Return, kVK_ANSI_KeypadEnter] {
            let event = try key("\r", code: code, modifiers: .command)
            #expect(OverlayPanelController.match(for: event, screen: .applications,
                firstResponder: nil, matcher: &matcher) == .command(.showWindows))
            let repeated = try key("\r", code: code, modifiers: .command, repeat: true)
            #expect(OverlayPanelController.match(for: repeated, screen: .applications,
                firstResponder: nil, matcher: &matcher) == .consumed)
        }
    }

    @Test(arguments: [BrowserScreen.applications, .windows(applicationID: 1)])
    func customNavigationWorksOutsideTheSearchField(screen: BrowserScreen) throws {
        var matcher = NavigationKeyMatcher(bindings: .vim)
        let left = try key("h", code: kVK_ANSI_H)
        #expect(OverlayPanelController.match(for: left, screen: screen,
            firstResponder: nil, matcher: &matcher) == .command(.moveLeft))
        let first = try key("g", code: kVK_ANSI_G, at: 1)
        let second = try key("g", code: kVK_ANSI_G, at: 1.1)
        #expect(OverlayPanelController.match(for: first, screen: screen,
            firstResponder: nil, matcher: &matcher) == .consumed)
        #expect(OverlayPanelController.match(for: second, screen: screen,
            firstResponder: nil, matcher: &matcher) == .command(.moveToListStart))
    }

    @Test func numbersSelectWindowsButRemainSearchInputInApplications() throws {
        var matcher = NavigationKeyMatcher(bindings: .vim)
        let event = try key("1", code: kVK_ANSI_1)
        #expect(OverlayPanelController.match(for: event, screen: .applications,
            firstResponder: nil, matcher: &matcher) == .unhandled)
        #expect(OverlayPanelController.match(for: event, screen: .windows(applicationID: 1),
            firstResponder: nil, matcher: &matcher) == .command(.chooseNumber(1)))
    }
}
#endif
