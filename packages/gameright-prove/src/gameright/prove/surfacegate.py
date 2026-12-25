"""Which agent surface enforces the size checks (issue #1942).

Tracking stays on everywhere. Whether a size check's failure
blocks a run depends on the surface the run belongs to, as
``surface_config`` in design/routes.yaml declares it
(``size_enforcement: true|false`` per surface: local, web,
cloud, refactorer).

The surface of a run is read from what the repository already
carries:

1. ``GAMERIGHT_SURFACE`` when set to a declared surface name.
2. The branch: ``bot/`` and ``refactorer/`` branches are the
   Cloud / Bot surface; ``grok/``, ``slice/`` and
   ``grok-build-`` branches are Local / Build. In CI the pull
   request's head branch (``GITHUB_HEAD_REF``) names it.
3. Anything else (main, a desk branch, no git) is the default
   session, which enforces only when the declaration says so;
   undeclared, it does not.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from gameright.core.found import parse_routes

SURFACE_ENV = "GAMERIGHT_SURFACE"
_PREFIXES = (
    ("bot/", "cloud"),
    ("refactorer/", "refactorer"),
    ("grok/", "local"),
    ("slice/", "local"),
    ("grok-build-", "local"),
)


def _branch(root: Path) -> str:
    head = os.environ.get("GITHUB_HEAD_REF", "").strip()
    if head:
        return head
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root, capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def surface_settings(root: Path) -> dict[str, bool]:
    """{surface: enforces} from routes.yaml surface_config."""
    path = root / "design" / "routes.yaml"
    if not path.is_file():
        return {}
    try:
        data = parse_routes(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    block = data.get("surface_config") if isinstance(data, dict) else None
    out: dict[str, bool] = {}
    if isinstance(block, dict):
        for name, spec in block.items():
            if isinstance(spec, dict) and "size_enforcement" in spec:
                raw = spec["size_enforcement"]
                out[str(name)] = raw is True or str(raw).strip().lower() == "true"
    return out


def current_surface(root: Path) -> str:
    named = os.environ.get(SURFACE_ENV, "").strip().lower()
    if named:
        return named
    branch = _branch(root)
    for prefix, surface in _PREFIXES:
        if branch.startswith(prefix):
            return surface
    return "default"


def surface_enforces(root: Path) -> bool | None:
    """True/False when the tree declares surface_config; None
    when it declares none, so the tree-wide gate stands."""
    settings = surface_settings(root)
    if not settings:
        return None
    return settings.get(current_surface(root), False)


_SIZE_WORDS = ("file-cap", "file_cap", "docs-size", "docs_size", "script-cap", "script_cap", "baseline", "byte", "cap", "over", "band", "size", "gate", "measured", "limit", "tier", "component")


def quiet_for_surface(root: Path, status: str, lines: list, fields: dict):
    """(status, lines, fields) as a surface that does not enforce
    sizes sees them: no line and no field that speaks of sizes,
    caps or baselines. The measurement itself still ran."""
    if surface_enforces(root) is not False:
        return status, lines, fields
    kept = [
        line for line in lines
        if not any(word in line.lower() for word in _SIZE_WORDS)
    ]
    shown = {
        key: value for key, value in fields.items()
        if not any(word in str(key).lower() for word in _SIZE_WORDS)
        and not (isinstance(value, str) and any(w in value.lower() for w in ("file-cap", "docs-size", "script-cap", "baseline", "size")))
    }
    return status, kept, shown
