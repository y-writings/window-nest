#!/usr/bin/env python3
"""Reject @State wrappers that omit initialValue.

A bare @State is parsed as the zero-argument SwiftUIMacros.StateMacro on the
macOS 27 SDK. Command Line Tools do not ship that macro, so the build fails.
Spell the property-wrapper initializer out as @State(initialValue:).
"""

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MESSAGE = "@State(initialValue:) と書く。引数なしの @State は SwiftUIMacros.StateMacro を選び、Command Line Tools ではビルドできない。"


def mask_non_code(source: str) -> str:
    """Blank comments and strings while keeping indexes and newlines."""
    out = list(source)
    i = 0
    n = len(source)
    while i < n:
        if source.startswith("//", i):
            j = source.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        if source.startswith("/*", i):
            j = source.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
            continue
        if source.startswith('"""', i):
            j = source.find('"""', i + 3)
            j = n if j < 0 else j + 3
            for k in range(i, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
            continue
        if source[i] == '"':
            j = i + 1
            while j < n:
                if source[j] == "\\":
                    j += 2
                    continue
                if source[j] == '"':
                    j += 1
                    break
                j += 1
            for k in range(i, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j
            continue
        i += 1
    return "".join(out)


def violations(source: str, path: str) -> list[str]:
    masked = mask_non_code(source)
    found = []
    for match in re.finditer(r"@State\b", masked):
        if re.match(r"\s*\(\s*initialValue\s*:", masked[match.end() :]):
            continue
        line = source.count("\n", 0, match.start()) + 1
        snippet = source.splitlines()[line - 1].strip()
        found.append(f"{path}:{line}: {snippet}: {MESSAGE}")
    return found


def iter_swift_files(paths: list[pathlib.Path]) -> list[pathlib.Path]:
    files = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(item for item in path.rglob("*.swift") if ".build" not in item.parts))
        elif path.suffix == ".swift":
            files.append(path)
    return files


def main(argv: list[str]) -> int:
    paths = [pathlib.Path(arg) for arg in argv] or [ROOT / "Sources"]
    found = []
    for path in iter_swift_files(paths):
        found.extend(violations(path.read_text(), str(path)))
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
