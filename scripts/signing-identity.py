"""Read only the signing selector from the explicitly selected checkout."""

import os
from pathlib import Path
import sys

if sys.version_info < (3, 11):
    sys.exit("YORORAJI_CONFIG_ROOT requires Python 3.11 or newer")

import tomllib

root = Path(os.environ.get("YORORAJI_CONFIG_ROOT", ""))
project = Path(__file__).resolve().parents[1]

try:
    if not root.is_absolute() or root.resolve().is_relative_to(project):
        sys.exit("YORORAJI_CONFIG_ROOT must be an absolute directory outside Window Nest")
    config = (root / "window-nest/config.toml").resolve(strict=True)
    if not config.is_relative_to(root.resolve()) or config.is_relative_to(project):
        sys.exit("window-nest/config.toml must stay in the external checkout")
    if not config.is_file():
        sys.exit("Expected a regular window-nest/config.toml file")
    with config.open("rb") as source:
        data = tomllib.load(source)
except (OSError, ValueError, RuntimeError):
    sys.exit("Cannot read window-nest/config.toml as TOML in YORORAJI_CONFIG_ROOT")

env = data.get("env", {})
if data.keys() - {"env"} or not isinstance(env, dict) or env.keys() - {"CODE_SIGN_IDENTITY"}:
    sys.exit("Only [env] CODE_SIGN_IDENTITY is supported in window-nest/config.toml")
identity = env.get("CODE_SIGN_IDENTITY", "")
if not isinstance(identity, str) or any(c in identity for c in "\0\r\n"):
    sys.exit("CODE_SIGN_IDENTITY must be a single-line string")
print(identity or "-")
