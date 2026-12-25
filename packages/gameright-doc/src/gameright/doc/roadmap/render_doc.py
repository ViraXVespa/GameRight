from __future__ import annotations
from datetime import date
from .constants import BEGIN, END
from .model import Roadmap
from .render_doc_front import _doc_front, _doc_table, _pen_section, _remains_block, _stretch_section
from .render_readme import _done_line, _pillar_groups


def _roadmap_doc_body(
    rm: Roadmap, today: date, noun: str, rows: list, remains: list, completed: list
) -> str:
    """The ROADMAP.md skeleton both modes share: the front matter,
    the group table, the what-remains sections, the stretch
    section, the holding pen, and the completed sections.

    ``rows`` is the table's (group, its items) pairs; ``remains``
    and ``completed`` are (super-heading or None, [(heading,
    items)]) sections in render order — a mode with a grouping
    level above its groups (milestone mode's retired pillar
    layering) passes its super-headings there, a flat mode passes
    one None section."""
    counted = rm.counted_items()
    open_items = [it for it in counted if it.status != "done"]
    lines = _doc_front(rm, today)
    lines += _doc_table(rm, noun, rows)
    lines += ["", f"## What remains ({len(open_items)})", ""]
    if not open_items:
        lines.append(
            "(nothing — every piece is done)" if counted else "(no items yet)"
        )
    n = 0
    for sup, blocks in remains:
        if sup is not None:
            lines += [sup, ""]
        for heading, mine in blocks:
            n = _remains_block(lines, n, heading, mine)
    lines += _stretch_section(rm)
    pen_lines, n = _pen_section(rm, n)
    lines += pen_lines
    done_items = [it for it in counted if it.status == "done"]
    lines += [f"## Completed ({len(done_items)})", ""]
    if not done_items:
        lines.append("(nothing completed yet)")
    for sup, blocks in completed:
        if sup is not None:
            lines += [sup, ""]
        for heading, mine in blocks:
            lines += [heading, ""]
            lines += [_done_line(it) for it in mine]
            lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def roadmap_doc(rm: Roadmap, today: date | None = None) -> str:
    """The full generated ROADMAP.md text (LF, one trailing newline).

    ``today`` dates the pace read; it defaults to the real today,
    and tests pass a fixed date so the read is pinned."""
    if today is None:
        today = date.today()
    if rm.mode == "pillars":
        return _roadmap_doc_pillars(rm, today)
    # Milestone mode only (pillar mode returned above): a valid
    # roadmap here declares no pillars — ``roadmap_problems``
    # refuses the retired #118 layering — so the table is the
    # four-column milestone table, with no pillar column to fill.
    counted = rm.counted_items()
    rows = [
        (m, rm.items_of(m.id))
        for _pillar, milestones in _pillar_groups(rm)
        for m in milestones
    ]
    remains: list = []
    completed: list = []
    for pillar, milestones in _pillar_groups(rm):
        sup = None
        if pillar is not None and any(
            rm.items_of(m.id) and any(it.status != "done" for it in rm.items_of(m.id))
            for m in milestones
        ):
            sup = f"### {pillar.id} — {pillar.title}"
        blocks = []
        for m in milestones:
            mine = [
                it for it in rm.items_of(m.id)
                if it.status != "done" and it in counted
            ]
            if mine:
                heading = (
                    f"#### {m.id} ({len(mine)})"
                    if pillar is not None
                    else f"### {m.id} ({len(mine)})"
                )
                blocks.append((heading, mine))
        remains.append((sup, blocks))
        sup = None
        if pillar is not None and any(
            any(it.status == "done" for it in rm.items_of(m.id)) for m in milestones
        ):
            sup = f"### {pillar.id} — {pillar.title}"
        blocks = []
        for m in milestones:
            mine = [
                it for it in rm.items_of(m.id)
                if it.status == "done" and it in counted
            ]
            if mine:
                heading = (
                    f"#### {m.id} ({len(mine)})"
                    if pillar is not None
                    else f"### {m.id} ({len(mine)})"
                )
                blocks.append((heading, mine))
        completed.append((sup, blocks))
    return _roadmap_doc_body(rm, today, "Milestone", rows, remains, completed)


def _roadmap_doc_pillars(rm: Roadmap, today: date) -> str:
    """ROADMAP.md for a pillar-mode roadmap: the pillars are the
    groups, and the layout mirrors the milestone-mode document."""
    counted = rm.counted_items()
    rows = [(p, rm.items_of_group(p.id)) for p in rm.pillars]
    remains_blocks = []
    completed_blocks = []
    for p in rm.pillars:
        mine = [
            it for it in rm.items_of_group(p.id)
            if it.status != "done" and it in counted
        ]
        if mine:
            remains_blocks.append((f"### {p.id} — {p.title} ({len(mine)})", mine))
        mine = [
            it for it in rm.items_of_group(p.id)
            if it.status == "done" and it in counted
        ]
        if mine:
            completed_blocks.append((f"### {p.id} — {p.title} ({len(mine)})", mine))
    return _roadmap_doc_body(
        rm, today, "Pillar", rows, [(None, remains_blocks)], [(None, completed_blocks)]
    )


def _without_pace(text: str) -> str:
    """A ROADMAP.md text with its pace section removed. The pace
    read is a dated snapshot: it changes as days pass without the
    source changing, so render/check compare the document with the
    section normalised out (the section's presence must still
    match — see ``_has_pace``)."""
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("## Pace"):
            i += 1
            while i < len(lines) and not (
                lines[i].startswith("## ") or lines[i].startswith("|")
            ):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def _has_pace(text: str) -> bool:
    return any(line.startswith("## Pace") for line in text.split("\n"))


def _doc_current(before: str, fresh: str) -> bool:
    """Whether a stored ROADMAP.md counts as current against a
    fresh render: identical, or identical once the dated pace
    snapshots are normalised out (and both carry one, or neither)."""
    if before == fresh:
        return True
    return _has_pace(before) == _has_pace(fresh) and (
        _without_pace(before) == _without_pace(fresh)
    )


def _readme_span(text: str) -> tuple[int, int] | None:
    """(start, end) of the BEGIN..END span in README text, or None."""
    i, j = text.find(BEGIN), text.find(END)
    if i < 0 or j < i:
        return None
    return i, j + len(END)
