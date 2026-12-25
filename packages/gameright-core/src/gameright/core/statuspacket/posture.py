from __future__ import annotations
import json
from datetime import date, datetime, timezone
from pathlib import Path
from .. import scenarioprofile
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    parse_routes,
)
from .configkeys import CONFIG_REL, DEFAULT_REQUESTER, PACKET_KIND, PACKET_VERSION, _iso, _parse_ts
from .clocks import _clock_line, _clocks, _packet_path, _read_finish
from .roadmapdb import _db_repo_section
from .roadmapread import _read_repo
from .stamps import _stamp_from_section, _stamp_reuse
from .summaryline import _repo_summary_line
from .roadmapgithub import _roadmap_section
from .citations import _stamp_head_words
from .configparse import is_path_entry
from .config import load_config
from .state import load_stamps, load_state, save_state
from .watch import resolve_watch


def _repo_posture(repo: str, root: Path, config, root_posture) -> tuple[str, str]:
    """(state, naming) for one pool entry's board read:
    "github" reads as usual; any other state degrades
    the entry's board-derived sections, with the naming
    saying why in plain words."""
    if is_path_entry(repo):
        return "path", (
            "the pool entry names a path, not a repo — no "
            "GitHub board stands behind it, so its "
            "board-derived sections read unmeasured; its "
            "local gauges read from the tree at the path"
        )
    if root_posture.source_control != "github":
        return root_posture.source_control, (
            "the running tree's source-control posture is "
            f"{root_posture.source_control} (recorded in "
            "SETUP_NOTES.md), so no repo's board is read "
            "from GitHub in this run"
        )
    raw = config.checkouts.get(repo)
    if raw:
        checkout = Path(raw).expanduser()
        if not checkout.is_absolute():
            checkout = root / checkout
        own, problem = scenarioprofile.recorded_posture(checkout)
        if problem:
            return "problem", problem
        if own.source_control != "github":
            return own.source_control, (
                f"{repo}'s own tree records the "
                f"source-control posture {own.source_control} "
                "(in its SETUP_NOTES.md), so its board is "
                "not read from GitHub"
            )
    return "github", ""
