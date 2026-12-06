#!/usr/bin/env python3
"""Every copied bundle ID must match Resources/Info.plist.

The plist is the identity macOS, Homebrew, and tccutil use. The activation
logger retyped that identity and drifted. Use the plist value, including
Logger subsystem.
"""

import pathlib
import plistlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLIST = ROOT / "Resources" / "Info.plist"
SKIP_DIRS = {".git", ".build", "__pycache__"}
TEXT_SUFFIXES = {".swift", ".py", ".rb", ".md", ".plist", ".sh", ".yml", ".yaml", ".toml", ".json"}
IDENTIFIER = re.compile(r"\b(?:[A-Za-z0-9-]+\.)+WindowNest\b")


def bundle_identifier() -> str:
    with PLIST.open("rb") as handle:
        value = plistlib.load(handle).get("CFBundleIdentifier")
    if not isinstance(value, str) or not value:
        sys.exit(f"{PLIST}: CFBundleIdentifier が読めない。バンドル ID の正本は Resources/Info.plist。")
    return value


def iter_files() -> list[pathlib.Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in TEXT_SUFFIXES:
            continue
        if SKIP_DIRS.intersection(path.relative_to(ROOT).parts):
            continue
        files.append(path)
    return sorted(files)


def violations(identifier: str, paths: list[pathlib.Path] | None = None) -> list[str]:
    found = []
    for path in paths if paths is not None else iter_files():
        text = path.read_text(errors="replace")
        for line_number, line in enumerate(text.splitlines(), start=1):
            for match in IDENTIFIER.finditer(line):
                if match.group(0) == identifier:
                    continue
                found.append(
                    f"{path}:{line_number}: {match.group(0)}: "
                    f"バンドル ID は Resources/Info.plist の CFBundleIdentifier（{identifier}）と揃える。"
                    "Logger の subsystem も同じ ID にする。"
                )
    return found


def main(argv: list[str]) -> int:
    identifier = bundle_identifier()
    paths = [pathlib.Path(arg) for arg in argv] or None
    found = violations(identifier, paths)
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
