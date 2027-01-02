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
        self.root = base / "external config"
        self.config = self.root / "window-nest/config.toml"
        self.config.parent.mkdir(parents=True)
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
        record = self.repo / "signed"
        record.unlink(missing_ok=True)
        result = subprocess.run(args, cwd=self.repo, env=self.env, capture_output=True, text=True)
        if expected is None:
            self.assertNotEqual(result.returncode, 0)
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

    @unittest.skipUnless(sys.version_info >= (3, 11), "external TOML needs Python 3.11")
    def test_external_path(self):
        self.config.write_text("[env]")
        (self.repo / "window-nest").symlink_to(self.config.parent)
        for path in ("", "../external config", str(self.repo)):
            self.env["YORORAJI_CONFIG_ROOT"] = path
            self.app(None)
        self.config.unlink()
        (self.repo / "local.toml").write_text("[env]")
        self.config.symlink_to(self.repo / "local.toml")
        self.env["YORORAJI_CONFIG_ROOT"] = str(self.root)
        self.app(None)

    @unittest.skipUnless(sys.version_info >= (3, 11), "external TOML needs Python 3.11")
    def test_external_is_data(self):
        self.env.update(YORORAJI_CONFIG_ROOT=str(self.root), CODE_SIGN_IDENTITY="Old")
        self.app(None)
        for invalid in ("[env", "[env]\nCODE_SIGN_IDENTITY = 42", "[tools]", "[env]\nOTHER = 1"):
            self.config.write_text(invalid)
            self.app(None)
        for optional in ("[env]", '[env]\nCODE_SIGN_IDENTITY = ""'):
            self.config.write_text(optional)
            self.app("-")
        value = 'Test "Name" $(touch evaluated) $HOME'
        self.config.write_text(f"[env]\nCODE_SIGN_IDENTITY = '{value}'")
        self.app(value)
        self.assertFalse((self.repo / "evaluated").exists())

    @unittest.skipUnless(shutil.which("mise") and sys.version_info >= (3, 11), "requires mise and Python 3.11")
    def test_mise_switch_and_rollback(self):
        self.app("-", mise=True)
        (self.repo / ".mise/config.local.toml").write_text('[env]\nCODE_SIGN_IDENTITY = "Local"')
        self.config.write_text('[env]\nCODE_SIGN_IDENTITY = "External"')
        self.app("Local", mise=True)
        self.env["YORORAJI_CONFIG_ROOT"] = str(self.root)
        self.app("External", mise=True)
        self.config.write_text("[env]")
        self.app("-", mise=True)
        self.config.write_text("[env")
        self.app(None, mise=True)
        del self.env["YORORAJI_CONFIG_ROOT"]
        self.app("Local", mise=True)
