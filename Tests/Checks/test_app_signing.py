"""Exercise the app target in a disposable tree without building or signing."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class AppSigningTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.repo = base / "checkout"
        self.config = base / ".config/yororaji/infra-config-private/window-nest/config.toml"
        for name in (
            "Makefile",
            "Resources/Info.plist",
            ".miserc.toml",
            ".mise/config.toml",
            ".mise/config.baseline.toml",
            "scripts/build-app.sh",
            "scripts/signing-identity.py",
        ):
            target = self.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, target)
        tools = base / "bin"
        tools.mkdir()
        for name, command in {
            "swift": "mkdir -p .build/release && touch .build/release/WindowNest",
            "codesign": "printf '%s\\n' \"$@\" > signed",
        }.items():
            tool = tools / name
            tool.write_text("#!/bin/sh\n" + command + "\n")
            tool.chmod(0o755)
        (tools / "python3").symlink_to(sys.executable)
        self.env = dict(
            HOME=str(base),
            PATH=f"{tools}:{os.environ['PATH']}",
            MISE_OFFLINE="1",
            MISE_TRUSTED_CONFIG_PATHS=str(self.repo),
        )

    def app(self, expected, *options, mise=False):
        args = ["mise", "run", "app"] if mise else ["make", "app", *options]
        built = self.repo / ".build/release/WindowNest"
        built.unlink(missing_ok=True)
        record = self.repo / "signed"
        record.unlink(missing_ok=True)
        result = subprocess.run(args, cwd=self.repo, env=self.env, capture_output=True, text=True)
        if expected is None:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(built.exists())
            self.assertFalse(record.exists())
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                record.read_text().splitlines(),
                ["--force", "--sign", expected, ".build/WindowNest.app"],
            )

    def test_default_and_shell(self):
        self.app("-")
        self.env["CODE_SIGN_IDENTITY"] = "Shell"
        self.app("Shell")
        self.app("Make Override", "CODE_SIGN_IDENTITY=Make Override")

    def test_invalid_external_never_uses_shell(self):
        self.env["CODE_SIGN_IDENTITY"] = "Old"
        self.config.parent.mkdir(parents=True)
        self.app("Old")
        for invalid in (
            "",
            "[env",
            "[env]",
            "[env]\nCODE_SIGN_IDENTITY = 42",
            '[env]\nCODE_SIGN_IDENTITY = "bad\\nname"',
            "[tools]",
            "[env]\nCODE_SIGN_IDENTITY = 'New'\nOTHER = 1",
        ):
            with self.subTest(invalid=invalid):
                self.config.write_text(invalid)
                self.app(None)
        self.config.unlink()
        self.config.symlink_to(self.repo / "local.toml")
        self.app(None)
        (self.repo / "local.toml").write_text('[env]\nCODE_SIGN_IDENTITY = "Local"')
        self.app(None)

    @unittest.skipIf(os.geteuid() == 0, "root can read files without permission bits")
    def test_unreadable_external_stops_before_build(self):
        self.env["CODE_SIGN_IDENTITY"] = "Old"
        self.config.parent.mkdir(parents=True)
        self.config.write_text('[env]\nCODE_SIGN_IDENTITY = "External"')
        self.config.chmod(0)
        self.app(None)

    @unittest.skipUnless(sys.version_info >= (3, 11), "external TOML needs Python 3.11")
    def test_external_is_data(self):
        self.config.parent.mkdir(parents=True)
        self.env["CODE_SIGN_IDENTITY"] = "Old"
        self.config.write_text('[env]\nCODE_SIGN_IDENTITY = ""')
        self.app("-")
        value = 'Test "Name" $(touch evaluated) $HOME'
        self.config.write_text(f"[env]\nCODE_SIGN_IDENTITY = '{value}'")
        self.app(value, "CODE_SIGN_IDENTITY=Make Override")
        self.assertFalse((self.repo / "evaluated").exists())

    @unittest.skipUnless(
        shutil.which("mise") and sys.version_info >= (3, 11), "requires mise and Python 3.11"
    )
    def test_mise_switch_and_rollback(self):
        self.app("-", mise=True)
        (self.repo / ".mise/config.local.toml").write_text('[env]\nCODE_SIGN_IDENTITY = "Local"')
        self.app("Local", mise=True)
        self.config.parent.mkdir(parents=True)
        self.config.write_text('[env]\nCODE_SIGN_IDENTITY = "External"')
        self.app("External", mise=True)
        self.config.write_text('[env]\nCODE_SIGN_IDENTITY = ""')
        self.app("-", mise=True)
        self.config.write_text("[env]")
        self.app(None, mise=True)
        self.config.write_text("[env")
        self.app(None, mise=True)
        self.config.rename(self.config.with_suffix(".backup"))
        self.app("Local", mise=True)
