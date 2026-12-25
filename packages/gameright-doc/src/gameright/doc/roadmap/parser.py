from __future__ import annotations
import json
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
from .constants import GROUP_KEYS, ITEM_KEYS, ROADMAP_REL, SCALAR_TOP_KEYS, TOP_KEYS, _Refused
from .model import Item, Roadmap
from .model_groups import Milestone, Pillar


# ---------------------------------------------------------------------------
# the subset parser
# ---------------------------------------------------------------------------


def _scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        try:
            value = json.loads(raw)
            if isinstance(value, str):
                return value
        except ValueError:
            pass
        return raw[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    return raw


def _value(lines: list[str], i: int, raw_value: str, indent: int) -> tuple[str, int]:
    """One entry's value starting on line ``i``; returns (text, next line).

    ``raw_value`` is what followed the colon on line ``i``. A folded
    block (``>`` / ``>-``) consumes the following lines that are blank
    or indented past ``indent``; the block's lines fold to one string
    with single spaces, the way YAML folds prose."""
    value = raw_value.strip()
    if value.startswith("|"):
        raise _Refused(
            f"{ROADMAP_REL} line {i + 1}: literal blocks (`|`) are outside "
            "the roadmap subset; use a folded block (`>-`)."
        )
    if value not in (">", ">-"):
        return _scalar(value), i + 1
    return _folded_block(lines, i, indent)


def _field(lines: list[str], i: int, content: str, item: Item) -> int:
    """Parse one item field whose text is ``content`` on line ``i``."""
    key, sep, value = content.partition(":")
    key = key.strip()
    if not sep or key not in ITEM_KEYS:
        raise _Refused(
            f"{ROADMAP_REL} line {i + 1}: an item field is one of "
            f"{', '.join(ITEM_KEYS)} (`key: value`), not {content!r}."
        )
    if key in item.spans:
        raise _Refused(f"{ROADMAP_REL} line {i + 1}: item field `{key}:` repeats.")
    text, nxt = _value(lines, i, value, 4)
    item.fields[key] = text
    item.spans[key] = (i, nxt - 1)
    item.end = nxt - 1
    return nxt


def _group_entry(
    lines: list[str], i: int, kind: str, eid: str, value: str
) -> tuple[Pillar | Milestone, int]:
    """One ``pillars:`` / ``milestones:`` entry starting on line ``i``;
    returns (entry, next line). A value on the entry line is the
    scalar shape (``M1: Title``); a bare ``M1:`` opens the nested
    shape — the kind's fields at four spaces (a folded title spans
    deeper lines)."""
    keys = GROUP_KEYS[kind]
    cls = Pillar if kind == "pillar" else Milestone
    if value.strip():
        title, nxt = _value(lines, i, value, 2)
        entry = cls(id=eid, title=title, start=i, end=nxt - 1)
        entry.field_spans["title"] = (i, nxt - 1)
        return entry, nxt
    entry = cls(id=eid, title="", start=i, end=i, nested=True)
    j = i + 1
    while j < len(lines):
        raw2 = lines[j]
        stripped2 = raw2.strip()
        if not stripped2 or stripped2.startswith("#"):
            j += 1
            continue
        if "\t" in raw2[: len(raw2) - len(raw2.lstrip())]:
            raise _Refused(
                f"{ROADMAP_REL} line {j + 1}: tabs are outside "
                "the roadmap subset; indent with spaces."
            )
        if len(raw2) - len(raw2.lstrip(" ")) != 4:
            break
        k2, sep2, v2 = stripped2.partition(":")
        k2 = k2.strip()
        if not sep2 or k2 not in keys:
            raise _Refused(
                f"{ROADMAP_REL} line {j + 1}: a {kind}'s fields "
                f"are one of {', '.join(keys)} "
                f"(`key: value`), not {stripped2!r}."
            )
        if k2 in entry.field_spans:
            raise _Refused(
                f"{ROADMAP_REL} line {j + 1}: {kind} field "
                f"`{k2}:` repeats."
            )
        text2, nxt = _value(lines, j, v2, 4)
        setattr(entry, k2, text2)
        entry.field_spans[k2] = (j, nxt - 1)
        entry.end = nxt - 1
        j = nxt
    return entry, j


def parse_roadmap(text: str) -> Roadmap:
    """Parse the roadmap subset; out-of-subset input refuses by line."""
    lines = text.split("\n")
    rm = Roadmap()
    section: str | None = None
    cur: Item | None = None
    i = 0
    while i < len(lines):
        raw = lines[i]
        lead = raw[: len(raw) - len(raw.lstrip())]
        if "\t" in lead:
            raise _Refused(
                f"{ROADMAP_REL} line {i + 1}: tabs are outside the roadmap "
                "subset; indent with spaces."
            )
        content = _content_line(raw)
        if content is None:
            i += 1
            continue
        stripped, indent = content
        if indent == 0:
            key, sep, value = stripped.partition(":")
            key = key.strip()
            if not sep or key not in TOP_KEYS:
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: expected a top-level "
                    f"`mode:`, `start:`, `deadline:`, `pillars:`, "
                    f"`milestones:` or `items:` line, not {stripped!r}."
                )
            if key in SCALAR_TOP_KEYS:
                if key in rm.top_lines:
                    raise _Refused(
                        f"{ROADMAP_REL} line {i + 1}: `{key}:` appears twice."
                    )
                text, nxt = _value(lines, i, value, 0)
                if not text:
                    raise _Refused(
                        f"{ROADMAP_REL} line {i + 1}: `{key}:` takes a "
                        "value on its own line."
                    )
                if key == "mode":
                    rm.mode_value = text
                elif key == "start":
                    rm.start = text
                else:
                    rm.deadline = text
                rm.top_lines[key] = i
                section = None
                cur = None
                i = nxt
                continue
            if value.strip() not in ("", "{}", "[]"):
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: `{key}:` takes a block "
                    "below it, not an inline value."
                )
            if key in rm.section_lines:
                raise _Refused(f"{ROADMAP_REL} line {i + 1}: `{key}:` appears twice.")
            rm.section_lines[key] = i
            section = key
            cur = None
            i += 1
            continue
        if section is None:
            raise _Refused(
                f"{ROADMAP_REL} line {i + 1}: content before any "
                "`pillars:` / `milestones:` / `items:` section."
            )
        if section in ("pillars", "milestones"):
            if indent != 2:
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: {section} entries indent "
                    "by two spaces."
                )
            if stripped == "-" or stripped.startswith("- "):
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: {section} are a map "
                    "(`ID: title`), not a list."
                )
            key, sep, value = stripped.partition(":")
            eid = key.strip()
            if not sep or not eid:
                raise _Refused(
                    f"{ROADMAP_REL} line {i + 1}: a {section[:-1]} entry "
                    "is `ID: title`."
                )
            entry, nxt = _group_entry(lines, i, section[:-1], eid, value)
            if section == "pillars":
                rm.pillars.append(entry)
            else:
                rm.milestones.append(entry)
            i = nxt
            continue
        # section == "items"
        if indent == 2 and (stripped == "-" or stripped.startswith("- ")):
            cur = Item(start=i, end=i)
            rm.items.append(cur)
            rest = stripped[1:].strip()
            i = _field(lines, i, rest, cur) if rest else i + 1
            continue
        if indent == 4 and cur is not None:
            i = _field(lines, i, stripped, cur)
            continue
        raise _Refused(
            f"{ROADMAP_REL} line {i + 1}: items are `- ` entries at two "
            "spaces with fields at four; anything else is outside the "
            "roadmap subset."
        )
    return rm
