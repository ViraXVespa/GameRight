from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import (
    Found,
    _action_result,
    _content_line,
    _fail,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _missing_root,
    _pass,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from gameright.core.doclayout import tree_path
from .constants import MID_RE, MODES, PILLAR_SCAFFOLD, ROADMAP_REL, SCAFFOLD, _Refused
from .model import Roadmap
from .edits import _append_section, _by_opt, _group_block, _insert_at, _set_group_field, _stretch_opt
from .write_actions import _load, _require_valid
from .edits_fields import _shift_positions


# ---------------------------------------------------------------------------
# actions
# ---------------------------------------------------------------------------


def _do_init(root: Path, opts: dict) -> Found:
    mode = str(opts.get("mode") or "milestones")
    if mode not in MODES:
        raise _Refused(f"--mode is {mode!r}; one of {', '.join(MODES)} is expected.")
    path = tree_path(root, ROADMAP_REL)
    if path.exists():
        raise _Refused(f"{ROADMAP_REL} already exists under {root}; refusing to overwrite it.")
    docio.write_text(path, PILLAR_SCAFFOLD if mode == "pillars" else SCAFFOLD)
    noun = "pillars" if mode == "pillars" else "milestones"
    return _pass(
        [f"wrote {ROADMAP_REL} (empty {mode} scaffold; add {noun} and items next)"],
        changed=1,
    )


def _group_insert(lines: list[str], rm: Roadmap, kind: str, block: list[str]) -> None:
    entries = rm.pillars if kind == "pillar" else rm.milestones
    at = _insert_at(rm, entries, f"{kind}s")
    if at is not None:
        lines[at:at] = block
    elif "items" in rm.section_lines:
        at = rm.section_lines["items"]
        lines[at:at] = [f"{kind}s:"] + block + [""]
    else:
        _append_section(lines, f"{kind}s:", block)


def _do_group(root: Path, opts: dict, kind: str) -> Found:
    """The `pillar` / `milestone` actions: create the group, or —
    with no --title on an existing group — set its `stretch:` /
    `by:` extras."""
    gid = str(opts.get("id") or "")
    title = str(opts.get("title") or "")
    if not MID_RE.match(gid):
        raise _Refused(
            f"{gid or '(no id)'} must be a {kind} id (letters, digits, dashes)."
        )
    if kind == "milestone" and opts.get("pillar") is not None:
        raise _Refused(
            "milestones no longer join pillars: that was the #118 "
            "layered shape, retired in roadmap model v3 — a roadmap "
            "is milestone-mode or pillar-mode. In pillar mode the "
            "items name their pillar directly (`add --pillar`)."
        )
    stretch = _stretch_opt(opts.get("stretch"))
    by = _by_opt(opts.get("by"))
    path, before, rm = _load(root)
    _require_valid(rm)
    want_mode = "pillars" if kind == "pillar" else "milestones"
    if rm.mode != want_mode:
        raise _Refused(
            f"this roadmap is in {rm.mode} mode, which has no "
            f"{kind}s — its groups are {rm.group_noun}s. To convert, "
            f"change `mode:` in {ROADMAP_REL} and regroup the items "
            "by hand."
        )
    existing = rm.group_by_id(gid)
    if existing is not None:
        if title:
            raise _Refused(f"{kind} {gid} already exists.")
        updates = [
            (key, val)
            for key, val in (("stretch", stretch), ("by", by))
            if val is not None
        ]
        if not updates:
            raise _Refused(f"{kind} {gid} already exists.")
        lines = before.text.split("\n")
        changed: list[str] = []
        for key, val in updates:
            did, splice = _set_group_field(
                lines, existing, kind, key, val or None
            )
            if splice is not None:
                _shift_positions(rm, splice[0], splice[1], existing)
            if did:
                changed.append(key if val else f"{key} (cleared)")
        if changed:
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
        note = ", ".join(changed) or "no change"
        return _pass(
            [f"{ROADMAP_REL}: {kind} {gid}: {note}"], id=gid, changed=len(changed)
        )
    if not title:
        raise _Refused(f"{kind} needs --title.")
    extras: dict[str, str] = {}
    if stretch:
        extras["stretch"] = stretch
    if by:
        extras["by"] = by
    lines = before.text.split("\n")
    _group_insert(lines, rm, kind, _group_block(gid, title, extras))
    docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    return _pass([f"{ROADMAP_REL}: {kind} {gid} added"], id=gid, changed=1)
