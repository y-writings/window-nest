"""Copied bundle IDs must match Resources/Info.plist.

The failing logger line is the one introduced in 595b6cf (PR #20).
"""

import pathlib
import plistlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECK = ROOT / "scripts/check_bundle_identifier.py"
PLIST = ROOT / "Resources" / "Info.plist"


def wrong_identifier() -> str:
    # Split so this test file does not itself contain a drifted identifier.
    return "com." + "y" + "writings." + "WindowNest"


class BundleIdentifierTests(unittest.TestCase):
    def test_repository_matches_the_plist(self):
        result = subprocess.run(
            [sys.executable, str(CHECK)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_historical_logger_subsystem_is_rejected(self):
        identifier = wrong_identifier()
        expected = plistlib.loads(PLIST.read_bytes())["CFBundleIdentifier"]
        line = (
            "    private static let logger = Logger("
            f'subsystem: "{identifier}", category: "WindowActivation")\n'
        )
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "MacWindowSystem.swift"
            path.write_text(line)
            result = subprocess.run(
                [sys.executable, str(CHECK), str(path)],
                capture_output=True,
                text=True,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn(identifier, result.stderr)
        self.assertIn(f"CFBundleIdentifier（{expected}）", result.stderr)
        self.assertNotIn(f'subsystem: "{expected}"', result.stderr)
