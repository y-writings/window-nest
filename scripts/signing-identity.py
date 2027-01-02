"""Emit a selector for the app build, or nothing when the shared file is absent."""

from pathlib import Path
import sys

root = Path.home() / ".config/yororaji/infra-config-private"
config = root / "window-nest/config.toml"
project = Path(__file__).resolve().parents[1]

try:
    # A broken link is a configuration error, not a signal to use legacy settings.
    try:
        config.lstat()
    except FileNotFoundError:
        for parent in config.parents:
            if parent.is_symlink():
                parent.resolve(strict=True)
        sys.exit(0)

    if sys.version_info < (3, 11):
        sys.exit("Reading window-nest/config.toml requires Python 3.11 or newer")
    import tomllib

    config = config.resolve(strict=True)
    if not config.is_relative_to(root.resolve()) or config.is_relative_to(project):
        sys.exit("window-nest/config.toml must stay in the external checkout")
    if not config.is_file():
        sys.exit("Expected a regular window-nest/config.toml file")
    with config.open("rb") as source:
        data = tomllib.load(source)
except (OSError, ValueError, RuntimeError):
    sys.exit("Cannot read window-nest/config.toml as TOML")

env = data.get("env")
if data.keys() != {"env"} or not isinstance(env, dict) or env.keys() != {"CODE_SIGN_IDENTITY"}:
    sys.exit("Expected only [env] CODE_SIGN_IDENTITY in window-nest/config.toml")
identity = env["CODE_SIGN_IDENTITY"]
if not isinstance(identity, str) or any(c in identity for c in "\0\r\n"):
    sys.exit("CODE_SIGN_IDENTITY must be a single-line string")
print(identity or "-")
