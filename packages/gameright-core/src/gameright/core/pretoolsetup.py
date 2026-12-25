"""gameright setup pretool: install, toggle and check the pre-tool denial hook (#1370).

The hook itself is `python -m gameright.core.pretool`. This command
writes the agent hook registration under `.grok/hooks/` and the
project's settings in `design/pretool.json`. `--off` turns the hook
off for the project (the registration may stay; the hook then allows
every call), `--on` turns it back on. `--check` reports and writes
nothing. `--uninstall` removes only the registration this tool wrote.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .found import Found, _fail, _pass, _root
from .pretool import CONFIG

HOOK_FILE = Path(".grok") / "hooks" / "gameright-pretool.json"
MARK = "gameright.core.pretool"


def registration() -> str:
    body = {
        "hooks": {
            "PreToolUse": [
                {"hooks": [{"type": "command", "command": f"{Path(sys.executable).name} -m {MARK}"}]}
            ]
        }
    }
    return json.dumps(body, indent=2) + "\n"


def _read_settings(root: Path) -> dict:
    path = root / CONFIG
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                return data
        except (OSError, ValueError):
            pass
    return {}


def act(root: Path, on: bool, off: bool, check: bool, uninstall: bool) -> Found:
    hook = root / HOOK_FILE
    settings = _read_settings(root)
    enabled = bool(settings.get("enabled", True))
    installed = hook.is_file() and MARK in hook.read_text(encoding="utf-8", errors="replace")
    foreign = hook.is_file() and not installed
    if check:
        state = "foreign" if foreign else ("installed" if installed else "missing")
        return Found(
            lines=[f"pretool hook: {state} at {HOOK_FILE.as_posix()}; project setting enabled={str(enabled).lower()}"],
            status="PASS" if installed else "INFO",
            fields={"hook": state, "enabled": str(enabled).lower()},
        )
    if uninstall:
        if foreign:
            return _fail([f"setup pretool: {HOOK_FILE.as_posix()} was not written by this tool; left as it stands."], error="foreign-hook")
        hook.unlink(missing_ok=True)
        return _pass([f"setup pretool: removed {HOOK_FILE.as_posix()}."], hook="missing")
    if on and off:
        return _fail(["setup pretool: pass --on or --off, not both."], error="on-and-off")
    if foreign:
        return _fail([f"setup pretool: {HOOK_FILE.as_posix()} exists and was not written by this tool; not overwritten."], error="foreign-hook")
    lines = []
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(registration(), encoding="utf-8", newline="\n")
    lines.append(f"setup pretool: hook registration written to {HOOK_FILE.as_posix()}.")
    if on or off or not (root / CONFIG).is_file():
        settings["enabled"] = not off
        (root / CONFIG).parent.mkdir(parents=True, exist_ok=True)
        (root / CONFIG).write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8", newline="\n")
    enabled = bool(settings.get("enabled", True))
    lines.append(f"setup pretool: project setting enabled={str(enabled).lower()} in {CONFIG.as_posix()}.")
    return _pass(lines, hook="installed", enabled=str(enabled).lower())


def pretool_setup(ctx) -> tuple[str, dict]:
    args = ctx.args
    found = act(
        _root(ctx),
        bool(getattr(args, "on", False)),
        bool(getattr(args, "off", False)),
        bool(getattr(args, "check", False)),
        bool(getattr(args, "uninstall", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
