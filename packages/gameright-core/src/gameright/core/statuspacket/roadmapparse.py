from __future__ import annotations
import math
import re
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
from .citations import _citations, _derived_status, _stands_ahead


# ---------------------------------------------------------------------------
# the roadmap summary reader — a subset scan of design/roadmap.yaml
# that mirrors the roadmap model's counting rules. It reads only
# what the packet reports: mode, dates, groups (id + stretch), and
# items (status, group, stretch, and the citation fields the
# derivation below stands on). Anything outside that subset is a
# plain-words problem, so the section degrades to a note instead
# of a guessed count.
#
# The derivation mirrors gameright.doc.roadmap's (#260): a cited
# item's state is computed from its issues' live states, a
# `manual:` item keeps its declared state, a cited item carrying
# `ahead:` stated evidence whose stored status stands ahead of
# the board's derivation keeps that stored status (#757), and
# the stored `status:` is only the fallback for when no board
# read stands behind the summary. Core cannot import the doc
# toolset, so the rule is mirrored here — and the mirror is
# pinned, not trusted: gameright-doc's test suite runs shared
# roadmap fixtures through both readers and asserts the same
# derived counts (the roadmap packet parity suite). The field
# sets below are part of the mirror and pinned the same way:
# the parity suite asserts them equal to the schema's own sets
# in gameright.doc.roadmap (ITEM_KEYS, the group keys, the top
# keys), so a field the schema gains fails that suite loudly
# instead of silently taking a packet read down (#1276).
# Citation collection is part of
# the mirror: the `issue:` field plus the "also cites #N" clauses
# in an item's `title`/`want` prose, consumed with the doc
# reader's strict list rule (DepthDriver's recorded convention
# for multi-issue items, #268) — the same source must yield the
# same citation set in both readers, or the two derivations can
# disagree while each looks complete.
# ---------------------------------------------------------------------------


_ROADMAP_SCALARS = ("mode", "start", "deadline")


_ROADMAP_SECTIONS = ("pillars", "milestones", "items")


_ROADMAP_ITEM_KEYS = {
    "id", "title", "milestone", "pillar", "issue", "status",
    "needs", "group", "stretch", "want", "manual", "ahead",
}


_ROADMAP_GROUP_KEYS = {"title", "stretch", "by", "pillar"}


_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}$")


def _summary_value(
    lines: list[str], i: int, raw_value: str, indent: int
) -> tuple[str, int, str]:
    """One entry's value on line ``i`` → (text, next line, problem).

    Mirrors the roadmap parser's folded-block handling: a ``>`` /
    ``>-`` value consumes the following deeper-indented lines and
    folds them to one string; a literal block is outside the subset."""
    value = raw_value.strip()
    if value.startswith("|"):
        return "", i + 1, (
            f"line {i + 1}: literal blocks (`|`) are outside the "
            "roadmap subset the summary reader understands"
        )
    if value not in (">", ">-"):
        return _yaml_scalar(value), i + 1, ""
    text, nxt = _folded_block(lines, i, indent)
    return text, nxt, ""


def _truthy(value: str) -> bool:
    return value.strip().lower() == "true"




def _roadmap_group_field(
    lines: list[str], i: int, content: str, cur_group: dict | None
) -> tuple[int, str]:
    key, sep, value = content.partition(":")
    key = key.strip()
    if not sep or key not in _ROADMAP_GROUP_KEYS:
        return i + 1, (
            f"line {i + 1}: a group field is one of "
            f"{', '.join(sorted(_ROADMAP_GROUP_KEYS))}, not {content!r}"
        )
    text, nxt, problem = _summary_value(lines, i, value, 4)
    if problem:
        return nxt, problem
    if key == "stretch" and cur_group is not None:
        cur_group["stretch"] = text
    return nxt, ""


def _roadmap_item_field(
    lines: list[str], i: int, content: str, cur_item: dict | None
) -> tuple[int, str]:
    key, sep, value = content.partition(":")
    key = key.strip()
    if not sep or key not in _ROADMAP_ITEM_KEYS:
        return i + 1, (
            f"line {i + 1}: an item field is one of "
            f"{', '.join(sorted(_ROADMAP_ITEM_KEYS))}, not {content!r}"
        )
    text, nxt, problem = _summary_value(lines, i, value, 4)
    if problem:
        return nxt, problem
    if key in (
        "id", "title", "status", "milestone", "pillar",
        "stretch", "issue", "manual", "want", "ahead",
    ) and cur_item is not None:
        cur_item[key] = text
    return nxt, ""


def _parse_roadmap_subset(
    lines: list[str],
) -> tuple[dict | None, str]:
    """(parsed, problem): the summary reader's subset scan of a
    roadmap source, shared by every consumer of the mirror — the
    summary's counting (``roadmap_summary``) and the per-item
    derivation read (``roadmap_item_states``) walk the same
    parse, so the two can never disagree about what the source
    says. ``parsed`` carries the mode, the dates, the groups and
    the items, each item a dict over the mirror's field set with
    ``status`` defaulted to ``planned``."""
    mode_value = ""
    start_s = ""
    deadline_s = ""
    groups: list[dict] = []
    items: list[dict] = []
    section: str | None = None
    cur_group: dict | None = None
    cur_item: dict | None = None

    i = 0
    while i < len(lines):
        raw = lines[i]
        content = _content_line(raw)
        if content is None:
            i += 1
            continue
        stripped, indent = content
        if indent == 0:
            key, sep, value = stripped.partition(":")
            key = key.strip()
            if not sep or key not in _ROADMAP_SCALARS + _ROADMAP_SECTIONS:
                return None, (
                    f"line {i + 1}: expected a roadmap top-level line "
                    f"(mode/start/deadline/pillars/milestones/items), "
                    f"not {stripped!r}"
                )
            if key in _ROADMAP_SCALARS:
                text, nxt, problem = _summary_value(lines, i, value, 0)
                if problem:
                    return None, problem
                if key == "mode":
                    mode_value = text
                elif key == "start":
                    start_s = text
                else:
                    deadline_s = text
                section = None
                cur_group = None
                cur_item = None
                i = nxt
                continue
            section = key
            cur_group = None
            cur_item = None
            i += 1
            continue
        if section in ("pillars", "milestones"):
            if indent == 2:
                key, sep, value = stripped.partition(":")
                gid = key.strip()
                if not sep or not gid:
                    return None, f"line {i + 1}: a group entry is `ID: title`"
                cur_group = {"id": gid, "stretch": ""}
                groups.append(cur_group)
                if value.strip():
                    _text, nxt, problem = _summary_value(lines, i, value, 2)
                    if problem:
                        return None, problem
                    i = nxt
                else:
                    i += 1
                continue
            if indent == 4 and cur_group is not None:
                nxt, problem = _roadmap_group_field(lines, i, stripped, cur_group)
                if problem:
                    return None, problem
                i = nxt
                continue
            return None, f"line {i + 1}: unexpected indentation in the {section} section"
        if section == "items":
            if indent == 2 and (stripped == "-" or stripped.startswith("- ")):
                cur_item = {
                    "id": "", "title": "", "status": "planned",
                    "milestone": "", "pillar": "", "stretch": "",
                    "issue": "", "manual": "", "want": "", "ahead": "",
                }
                items.append(cur_item)
                rest = stripped[1:].strip()
                if rest:
                    nxt, problem = _roadmap_item_field(lines, i, rest, cur_item)
                    if problem:
                        return None, problem
                    i = nxt
                else:
                    i += 1
                continue
            if indent == 4 and cur_item is not None:
                nxt, problem = _roadmap_item_field(lines, i, stripped, cur_item)
                if problem:
                    return None, problem
                i = nxt
                continue
            return None, f"line {i + 1}: unexpected indentation in the items section"
        return None, f"line {i + 1}: content before any roadmap section"

    for label, value in (("start", start_s), ("deadline", deadline_s)):
        if value and not _DATE_RE.fullmatch(value):
            return None, f"`{label}:` is {value!r}; a YYYY-MM-DD date is expected"
        if value:
            try:
                date.fromisoformat(value)
            except ValueError:
                return None, f"`{label}:` is {value!r}; not a real calendar date"

    return {
        "mode": mode_value, "start": start_s, "deadline": deadline_s,
        "groups": groups, "items": items,
    }, ""




