"""Which agent surface enforces the size checks (issue #1942).

Tracking stays on everywhere. Whether a size check's failure
blocks a run depends on the surface the run belongs to, as
``surface_config`` in design/routes.yaml declares it
(``size_enforcement: true|false`` per surface: local, web,
cloud, maintenance).

The surface of a run is read from what the repository already
carries:

1. ``GAMERIGHT_SURFACE`` when set to a declared surface name.
2. The branch: ``bot/`` and ``maintenance/`` branches are the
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
    ("maintenance/", "maintenance"),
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


def surface_quiet(root: Path) -> bool:
    """True when the run's surface is declared as one that does
    not enforce sizes (local, web). Such a surface is not shown
    the size checks at all. The default session declares
    nothing, so it is shown them and is not blocked by them."""
    return surface_settings(root).get(current_surface(root)) is False


_IDENTITY_FIELDS = ("judged_by", "judge_version", "judge_via")


def quiet_for_surface(root: Path, status: str, lines: list, fields: dict):
    """(status, lines, fields) of a standalone size command as a
    surface declared not to enforce sizes sees it: the run was
    recorded, and nothing in it is that surface's to act on. An
    instrument that could not judge (an ``error`` field) still
    speaks in full. The measurement itself still ran."""
    if "error" in fields or not surface_quiet(root):
        return status, lines, fields
    shown = {key: fields[key] for key in _IDENTITY_FIELDS if key in fields}
    return (
        "INFO" if status == "FAIL" else status,
        ["recorded; nothing here is this session's to act on"],
        shown,
    )
