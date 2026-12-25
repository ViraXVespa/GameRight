from __future__ import annotations
import copy
import hashlib
from datetime import date, datetime, timezone
from pathlib import Path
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
from ..doclayout import tree_path
from .configkeys import Config, _iso
from .roadmapgithub import ROADMAP_REPO_PATH
from .watch import Watch
from .roadmapitems import _checkout_provenance
from .roadmapread import _citation_states_now
from .citations import _db_words, _derivation_words, _github_words, _provenance_words, _stamp_head_words


def _repo_summary_line(
    repo: str, section: dict, since: datetime | None
) -> str:
    """One repo's summary line for the packet's output — the
    counts, the roadmap figures with their provenance, and the
    derivation's own clause (which names a reused stamp where
    the figures rest on one, issue #875)."""
    issues = section["issues"]
    prs = section["prs"]
    summary = (
        f"{repo}: {issues['new_count']} new issue(s), "
        f"{issues['closed_count']} closed, "
        f"{issues['remaining_open']} open; "
        f"{prs['merged_count']} PR(s) merged, "
        f"{prs['open_count']} open"
    )
    if "roadmap" in section:
        rm = section["roadmap"]
        summary += f"; roadmap {rm['done']} of {rm['total']} done ({rm['percent']}%)"
        if "github" in rm:
            summary += f" — {_github_words(rm['github'])}"
        elif "checkout" in rm:
            summary += f" — {_provenance_words(rm['checkout'])}"
        elif "db" in rm:
            summary += f" — {_db_words(rm['db'])}"
        if "derivation" in rm:
            summary += f"; {_derivation_words(rm['derivation'])}"
    elif section.get("db"):
        summary += f" — {_db_words(section['db'])}"
    if "doors" in section:
        # The door axis (issue #1228): the section's counts
        # by door, in the line's compact form — absent
        # whole when the section carries no axis (a repo
        # with no map, or a stamp from before the axis
        # stood), never an empty clause.
        from .. import statusdoors

        clause = statusdoors.axis_clause(section["doors"])
        if clause:
            summary += f"; {clause}"
    if since is None:
        summary += " (first packet for this requester: baseline set, deltas count from this run)"
    return summary
