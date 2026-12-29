from __future__ import annotations
from datetime import date
from .constants import STATE_LABELS
from .derived_state import _group_counts, _group_state, pace_lines
from .render_readme import _by_suffix
from .model import Roadmap


def _summary_lines(
    rm: Roadmap, counted: list, groups: list,
    pen_open: int, pen_done: int, stretch: list, today: date,
) -> list[str]:
    """The list read's summary body (GR #2719): the standing
    state in figures — the counts per state over the counted
    set, one line per group in the whole form's own rendering,
    the holding pen and the stretch set as counts, the pace,
    and the scoped and whole reads named. The whole read —
    every open item, the pen and stretch items named — stands
    behind `list --all` in `_do_list`."""
    lines: list[str] = []
    state_counts: dict[str, int] = {}
    for it in counted:
        state_counts[it.status] = state_counts.get(it.status, 0) + 1
    order = (
        ("planned", "Planned"), ("audited", "Audited"),
        ("in-progress", "In Progress"),
        ("pending-verification", "Pending Verification"),
        ("done", "Done"),
    )
    parts = [
        f"{label} {state_counts[s]}"
        for s, label in order if state_counts.get(s)
    ]
    parts += [
        f"{s} {state_counts[s]}"
        for s in sorted(state_counts)
        if s not in {status for status, _label in order}
    ]
    if parts:
        lines.append("by state: " + ", ".join(parts))
    for g in groups:
        items = rm.items_of_group(g.id)
        d, t = _group_counts(rm, items)
        state = STATE_LABELS[_group_state(rm, items)]
        lines.append(
            f"{g.id} — {g.title}: {d} of {t} done ({state}){_by_suffix(g)}"
        )
    if rm.pen_items():
        lines.append(f"Holding pen: {pen_open} open, {pen_done} done")
    if stretch and not rm.stretch_phase():
        st_open = sum(1 for it in stretch if it.status != "done")
        lines.append(
            f"Stretch — beyond the plan: {st_open} open, "
            f"{len(stretch) - st_open} done"
        )
    pace = pace_lines(rm, today)
    if pace:
        lines.append("Pace (estimate)")
        lines += [f"  {ln}" for ln in pace]
    lines.append(
        "one group or item in full: gameright doc roadmap "
        "show --id <id>; every open item: gameright doc "
        "roadmap list --all"
    )
    return lines
