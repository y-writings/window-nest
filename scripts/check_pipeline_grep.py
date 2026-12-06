#!/usr/bin/env python3
"""Reject grep -q on the right-hand side of a pipeline.

grep -q exits at the first match and sends SIGPIPE upstream. Under
pipefail that status is 141, so a successful command is reported as a
failure. Write grep ... >/dev/null instead. grep -q on a file is fine.
"""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".build"}
MESSAGE = "パイプの grep -q は最初の一致で SIGPIPE を送る。pipefail では終了コード 141 になる。grep ... >/dev/null と書く。"


def strip_comment(line: str) -> str:
    out = []
    quote = None
    i = 0
    while i < len(line):
        char = line[i]
        if quote:
            out.append(char)
            if char == "\\" and quote == '"':
                if i + 1 < len(line):
                    out.append(line[i + 1])
                    i += 2
                    continue
            if char == quote:
                quote = None
            i += 1
            continue
        if char in "\"'":
            quote = char
            out.append(char)
            i += 1
            continue
        if char == "#":
            break
        out.append(char)
        i += 1
    return "".join(out)


def split_commands(code: str) -> list[str]:
    """Split one AND/OR list into simple commands at ; and &."""
    parts = []
    buf = []
    quote = None
    i = 0
    while i < len(code):
        char = code[i]
        if quote:
            buf.append(char)
            if char == "\\" and quote == '"':
                if i + 1 < len(code):
                    buf.append(code[i + 1])
                    i += 2
                    continue
            if char == quote:
                quote = None
            i += 1
            continue
        if char in "\"'":
            quote = char
            buf.append(char)
            i += 1
            continue
        if char == ";":
            parts.append("".join(buf))
            buf = []
            i += 1
            continue
        if char == "&":
            previous = buf[-1] if buf else ""
            nxt = code[i + 1] if i + 1 < len(code) else ""
            if nxt == "&" or previous in "<>|":
                buf.append(char)
                i += 1
                if nxt == "&":
                    buf.append("&")
                    i += 1
                continue
            parts.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(char)
        i += 1
    parts.append("".join(buf))
    return parts


def split_pipes(code: str) -> list[str]:
    parts = []
    buf = []
    quote = None
    i = 0
    while i < len(code):
        char = code[i]
        if quote:
            buf.append(char)
            if char == "\\" and quote == '"':
                if i + 1 < len(code):
                    buf.append(code[i + 1])
                    i += 2
                    continue
            if char == quote:
                quote = None
            i += 1
            continue
        if char in "\"'":
            quote = char
            buf.append(char)
            i += 1
            continue
        if char == "|" and i + 1 < len(code) and code[i + 1] == "|":
            buf.append("||")
            i += 2
            continue
        if char == "|":
            parts.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(char)
        i += 1
    parts.append("".join(buf))
    return parts


def shell_words(segment: str) -> list[str]:
    words = []
    buf = []
    quote = None
    i = 0
    while i < len(segment):
        char = segment[i]
        if quote:
            if char == quote:
                quote = None
            else:
                buf.append(char)
            i += 1
            continue
        if char in "\"'":
            quote = char
            i += 1
            continue
        if char.isspace() or char in ";()":
            if buf:
                words.append("".join(buf))
                buf = []
            i += 1
            continue
        buf.append(char)
        i += 1
    if buf:
        words.append("".join(buf))
    return words


def segment_has_quiet_grep(segment: str) -> bool:
    words = shell_words(segment)
    for index, word in enumerate(words):
        if word.rsplit("/", 1)[-1] != "grep":
            continue
        for option in words[index + 1 :]:
            if option == "--":
                break
            if option == "--quiet":
                return True
            if option.startswith("-") and not option.startswith("--") and "q" in option[1:]:
                return True
            if not option.startswith("-"):
                break
    return False


def ends_with_open_pipe(line: str) -> bool:
    code = strip_comment(line).rstrip()
    return code.endswith("|") and not code.endswith("||")


def logical_lines(text: str):
    pending = []
    start = 1
    for number, line in enumerate(text.splitlines(), start=1):
        if not pending:
            start = number
        pending.append(line[:-1] if line.endswith("\\") else line)
        if line.endswith("\\") or ends_with_open_pipe(line):
            continue
        yield start, "".join(pending)
        pending = []
    if pending:
        yield start, "".join(pending)


def violations(text: str, path: str) -> list[str]:
    found = []
    for line_number, line in logical_lines(text):
        for command in split_commands(strip_comment(line)):
            parts = split_pipes(command)
            if any(segment_has_quiet_grep(part) for part in parts[1:]):
                found.append(f"{path}:{line_number}: {MESSAGE}")
                break
    return found


def iter_scripts(paths: list[pathlib.Path]) -> list[pathlib.Path]:
    files = []
    for path in paths:
        if path.is_file() and path.suffix == ".sh":
            files.append(path)
            continue
        if not path.is_dir():
            continue
        for item in sorted(path.rglob("*.sh")):
            if SKIP_DIRS.intersection(item.parts):
                continue
            files.append(item)
    return files


def main(argv: list[str]) -> int:
    paths = [pathlib.Path(arg) for arg in argv] or [ROOT]
    found = []
    for path in iter_scripts(paths):
        found.extend(violations(path.read_text(), str(path)))
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
