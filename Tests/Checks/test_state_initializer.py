"""@State must spell the property-wrapper initializer.

The snippets are the declarations from bf8e673^ (PR #13), which failed to build
with macOS 27 Command Line Tools.
"""

import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECK = ROOT / "scripts/check_state_initializer.py"

# Sources/WindowNest/GlobalShortcut.swift and GlobalShortcutControls.swift
# at bf8e673^ (the parent of "fix: @State builds with macOS 27 Command Line Tools").
HISTORICAL = textwrap.dedent(
    """\
    struct NavigationBindingRow: View {
        @State private var recording = NavigationKeyRecording()
    }
    struct GlobalShortcutControls: View {
        @State private var draft: GlobalShortcutConfiguration
    }
    """
)

ACCEPTED = textwrap.dedent(
    """\
    struct Example: View {
        @State(initialValue: NavigationKeyRecording()) private var recording: NavigationKeyRecording
        @State(
            initialValue: GlobalShortcutConfiguration(keyCode: 0, modifiers: 0)
        )
        private var draft: GlobalShortcutConfiguration
        @StateObject private var model = Model()
        // @State private var commented = NavigationKeyRecording()
    }
    """
)


class StateInitializerTests(unittest.TestCase):
    def check(self, source):
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "Example.swift"
            path.write_text(source)
            return subprocess.run(
                [sys.executable, str(CHECK), str(path)],
                capture_output=True,
                text=True,
            )

    def test_repository_sources_spell_initial_value(self):
        result = subprocess.run(
            [sys.executable, str(CHECK)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_historical_bare_state_is_rejected(self):
        result = self.check(HISTORICAL)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr.count("@State(initialValue:)"), 2)
        self.assertIn("@State private var recording = NavigationKeyRecording()", result.stderr)
        self.assertIn("@State private var draft: GlobalShortcutConfiguration", result.stderr)

    def test_explicit_initializer_and_state_object_are_accepted(self):
        result = self.check(ACCEPTED)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
