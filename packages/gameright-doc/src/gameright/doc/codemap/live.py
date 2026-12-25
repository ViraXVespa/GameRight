from __future__ import annotations
from pathlib import Path
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots


# ---------------------------------------------------------------------------
# the live set — the demo's gd_lib.live_gd, over the tree's code roots
# ---------------------------------------------------------------------------


LIVE_GD_DIRS = DEFAULT_CODE_ROOTS


SKIP_PARTS = ("archives", ".archive_worktrees")


# A tree's live code: GDScript and Python files. The demo's set was
# .gd alone; .py joined it in issue #93 (see the module docstring).
LIVE_SUFFIXES = (".gd", ".py")


def live_code(root: Path, roots: list[str] | None = None) -> list[str]:
    """Every live code file (.gd, .py) under the code roots,
    repo-relative posix, sorted. Archives and worktree checkouts are
    not live. ``roots`` defaults to the demo's live dirs; build_check
    passes the tree's effective roots (its design/routes.yaml
    declaration, read through core's code_roots)."""
    found: list[str] = []
    for sub in LIVE_GD_DIRS if roots is None else roots:
        base = root / sub
        if not base.is_dir():
            continue
        for suffix in LIVE_SUFFIXES:
            for path in base.rglob(f"*{suffix}"):
                if not path.is_file():
                    continue
                rel = path.relative_to(root)
                if rel.parts[0] in SKIP_PARTS:
                    continue
                found.append(rel.as_posix())
    return sorted(found)
