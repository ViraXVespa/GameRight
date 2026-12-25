from __future__ import annotations
from dataclasses import dataclass, field
from .. import dupes_clone, dupes_gate


@dataclass(frozen=True)
class DupesConfig:
    """Scan scope for the dupes checker; the defaults are the demo's."""

    gd_dirs: tuple[str, ...] = ("scripts", "tools/data")
    py_dirs: tuple[str, ...] = ("tools",)
    skip_parts: frozenset = frozenset(
        {"archives", ".archive_worktrees", "_logs", "docs", ".git", "assets", "__pycache__", "retired"}
    )
    allow_rel: str = dupes_gate.DEFAULT_ALLOW


DEFAULT_CONFIG = DupesConfig()


# The sweep thresholds' defaults — the demo's, like the config
# above. extract.run and the find/run signatures below take
# these as their defaults, so the numbers have one home;
# gameright.godot.prove's check signatures mirror them as
# literals (the kit is imported lazily there, so they cannot
# be referenced — the mirror is deliberate and named at that
# site).
DEFAULT_MIN_LINES = 4


DEFAULT_MIN_BLOCK = 8


DEFAULT_MIN_RUN = 4


DEFAULT_MIN_CLONE = 6


DEFAULT_GATE_SCORE = 12


# gd_lib.SKIP_PARTS in the demo; DupesConfig.skip_parts carries it now.
SKIP = DEFAULT_CONFIG.skip_parts
