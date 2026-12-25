from __future__ import annotations
import json
from .constants import DOC_REL, STATE_LABELS
from .model import Item, Roadmap
from .model_groups import Milestone, Pillar
from .derived_state import _counts, _group_counts, _group_state


def _pct(done: int, total: int) -> int:
    return int(100 * done / total + 0.5) if total else 0


def _bar(done: int, total: int) -> str:
    filled = int(10 * done / total + 0.5) if total else 0
    return "█" * filled + "░" * (10 - filled)


# ---------------------------------------------------------------------------
# rendering — the README block and ROADMAP.md, from the source alone
# ---------------------------------------------------------------------------


def _pillar_groups(rm: Roadmap) -> list[tuple[Pillar | None, list[Milestone]]]:
    """Milestones in render order, as one ungrouped group. This is
    only reached in milestone mode (pillar mode renders through its
    own paths), and a valid milestone-mode roadmap declares no
    pillars — ``roadmap_problems`` refuses the retired #118 layering
    (a ``pillars:`` section, or milestones carrying ``pillar:``) — so
    there is never a pillar to group by here."""
    return [(None, list(rm.milestones))]


def _subgroup_key(it: Item) -> str:
    return it.group or it.needs or ""


def _subgroups(items: list[Item]) -> list[tuple[str, str, list[Item]]] | None:
    """(key, label, items) groups for one milestone's open work, or
    None when the work does not split — conditional subgroups render
    only when the items actually carry more than one key. The key is
    an item's ``group:`` when set, else its ``needs:``; order is the
    no-hardware bucket (no key, or ``none``) first, then alphabetical
    (DD's convention)."""
    by_key: dict[str, list[Item]] = {}
    for it in items:
        by_key.setdefault(_subgroup_key(it), []).append(it)
    if len(by_key) <= 1:
        return None

    def rank(key: str) -> tuple[int, str]:
        return (0, key) if key in ("", "none") else (1, key.lower())

    out: list[tuple[str, str, list[Item]]] = []
    for key in sorted(by_key, key=rank):
        members = by_key[key]
        if key == "":
            label = "no special needs"
        elif any(it.group == key for it in members):
            label = key
        else:
            label = f"needs {key}"
        out.append((key, label, members))
    return out


def _stretch_clause(rm: Roadmap) -> str:
    """The in-line stretch mention for summary lines, used while the
    plan is unfinished: stretch work sits beyond it, uncounted."""
    stretch = rm.stretch_items()
    if not stretch or rm.stretch_phase():
        return ""
    noun = "item" if len(stretch) == 1 else "items"
    return f", and {len(stretch)} stretch {noun} beyond the plan"


def _pen_split(rm: Roadmap) -> tuple[int, int]:
    """(unfinished, done) holding-pen counts — the split every
    headline pen number is built from. A pen item is finished
    only when its status is done (pending-verification is built,
    not finished, exactly as in the group counts)."""
    pen = rm.pen_items()
    done = sum(1 for it in pen if it.status == "done")
    return len(pen) - done, done


def _pen_phrase(open_n: int, done_n: int, lead: str) -> str:
    """The in-line pen mention, built once for every headline
    surface: empty when the pen is empty, the plain count while
    nothing in it is done, and the split count — unfinished as
    the number, finished noted after it — once some of it is
    done (#130). ``lead`` is the surface's own connector
    (", and " in the progress line, ", " in the list and check
    headers)."""
    if not open_n and not done_n:
        return ""
    text = f"{lead}{open_n} in the holding pen"
    if done_n:
        text += f" ({done_n} done)"
    return text


def _pen_clause(rm: Roadmap) -> str:
    """The progress line's pen mention (see _pen_phrase)."""
    open_n, done_n = _pen_split(rm)
    return _pen_phrase(open_n, done_n, ", and ")


def _readme_pen_line(rm: Roadmap) -> str:
    """The README block's pen line, in the same split as the
    headline: unfinished counted, finished noted (#130). While
    no pen item is done it reads exactly as it always has."""
    open_n, done_n = _pen_split(rm)
    noun = rm.group_noun
    if done_n:
        return (
            f"- Holding pen — {open_n} open ({done_n} done), "
            f"not yet assigned to a {noun}"
        )
    return f"- Holding pen — {open_n} not yet assigned to a {noun}"


def _progress_line(rm: Roadmap) -> str:
    done, total = _counts(rm.counted_items())
    line = f"**{done} of {total} pieces done ({_pct(done, total)}%)"
    line += _pen_clause(rm)
    line += _stretch_clause(rm)
    line += ".**"
    if rm.stretch_items() and rm.stretch_phase():
        line += " The plan is complete — the roadmap is in its stretch phase."
    return line


def badge_text(rm: Roadmap) -> str:
    """The shields.io endpoint JSON for the roadmap badge — the same
    derived counts as every other surface, holding pen excluded and
    stretch excluded until the stretch phase."""
    done, total = _counts(rm.counted_items())
    pct = _pct(done, total)
    if pct >= 100:
        color = "brightgreen"
    elif pct >= 80:
        color = "yellowgreen"
    elif pct >= 50:
        color = "orange"
    else:
        color = "red"
    badge = {
        "schemaVersion": 1,
        "label": "roadmap",
        "message": f"{done} of {total} done · {pct}%",
        "color": color,
    }
    return json.dumps(badge, indent=2, ensure_ascii=False) + "\n"


def readme_block(rm: Roadmap) -> str:
    """The block content between the README markers (markers excluded)."""
    done, total = _counts(rm.counted_items())
    lines = [_progress_line(rm), "", f"{_bar(done, total)} {_pct(done, total)}%", ""]
    if rm.mode == "pillars":
        for p in rm.pillars:
            items = rm.items_of_group(p.id)
            d, t = _group_counts(rm, items)
            state = STATE_LABELS[_group_state(rm, items)]
            lines.append(f"- {p.id} — {p.title}: {d} of {t} done ({state})")
        pen = rm.pen_items()
        if pen:
            lines.append(_readme_pen_line(rm))
        if rm.pillars or pen:
            lines.append("")
        lines.append(f"Full roadmap: [ROADMAP.md]({DOC_REL})")
        return "\n".join(lines)
    for pillar, milestones in _pillar_groups(rm):
        if pillar is not None:
            lines.append(f"- {pillar.id} — {pillar.title}")
        for m in milestones:
            items = rm.items_of(m.id)
            d, t = _group_counts(rm, items)
            state = STATE_LABELS[_group_state(rm, items)]
            indent = "  - " if pillar is not None else "- "
            lines.append(f"{indent}{m.id} — {m.title}: {d} of {t} done ({state})")
    pen = rm.pen_items()
    if pen:
        lines.append(_readme_pen_line(rm))
    if rm.milestones or pen:
        lines.append("")
    lines.append(f"Full roadmap: [ROADMAP.md]({DOC_REL})")
    return "\n".join(lines)


def _item_line(it: Item) -> str:
    """One open item's what-remains text, without its list marker."""
    out = f"**{it.title}**"
    if it.needs:
        out += f" — needs {it.needs}"
    meta = f"`{it.id}`"
    if it.issue:
        meta += f", #{it.issue}"
    if it.status == "in-progress":
        meta += ", in progress"
    elif it.status == "pending-verification":
        meta += ", pending verification"
    out += f" ({meta})"
    out += f": {it.want}" if it.want else "."
    return out


def _remains_line(n: int, it: Item) -> str:
    return f"{n}. {_item_line(it)}"


def _done_line(it: Item) -> str:
    out = f"- **{it.title}** (`{it.id}`)"
    out += f": {it.want}" if it.want else "."
    return out


def _by_suffix(entry) -> str:
    return f" (by {entry.by})" if entry.by else ""
