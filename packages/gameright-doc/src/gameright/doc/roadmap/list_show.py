from __future__ import annotations
from datetime import date
from pathlib import Path
from .. import roadmap_labels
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
from .derive import Derivation
from .constants import ROADMAP_REL, STATE_LABELS, _Refused
from .render_readme import _by_suffix, _pct, _pen_phrase, _pen_split, _subgroups
from .derived_state import _counts, _group_counts, _group_state, pace_lines
from .triage import _issue_suffix, _resource_markers, _status_word
from .model import _truthy


def _do_list(root: Path, d: Derivation, today: date, opts: dict) -> Found:
    # `deriv` because the group-summary loop below binds `d` to a
    # done-count; the label layer reads the derivation throughout.
    deriv = d
    rm = d.rm
    counted = rm.counted_items()
    done, total = _counts(counted)
    pen = rm.pen_items()
    pen_open, pen_done = _pen_split(rm)
    groups = rm.groups()
    header = (
        f"# roadmap under {root} ({len(groups)} {rm.group_noun}s, "
        f"{total} items, {done} done"
    )
    if pen:
        header += _pen_phrase(pen_open, pen_done, ", ")
    stretch = rm.stretch_items()
    if stretch and not rm.stretch_phase():
        header += f", {len(stretch)} stretch beyond the plan"
    elif stretch:
        header += ", stretch phase"
    lines = [header + ")"]
    # The default read is the summary: the standing state in
    # figures (the header, the counts per state, one line per
    # group, the pen and the stretch set as counts, the pace).
    # The whole read — every open item, the pen and stretch
    # items named — stands behind --all, byte-identical.
    whole = bool(opts.get("all"))
    if not whole:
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
        if not whole:
            continue
        open_items = [
            it for it in items if it.status != "done" and it in counted
        ]
        subgroups = _subgroups(open_items)
        if subgroups is None:
            for it in open_items:
                lines.append(
                    f"  open: {it.id} — {it.title} "
                    f"({_status_word(deriv, it)}){_issue_suffix(it)}"
                )
        else:
            for _key, label, members in subgroups:
                lines.append(f"  {label}:")
                for it in members:
                    lines.append(
                        f"    open: {it.id} — {it.title} "
                        f"({_status_word(deriv, it)}){_issue_suffix(it)}"
                    )
    if pen:
        if whole:
            lines.append("Holding pen")
            for it in pen:
                tag = "done" if it.status == "done" else "open"
                lines.append(
                    f"  {tag}: {it.id} — {it.title} "
                    f"({_status_word(deriv, it)}){_issue_suffix(it)}"
                )
        else:
            lines.append(
                f"Holding pen: {pen_open} open, {pen_done} done"
            )
    if stretch and not rm.stretch_phase():
        if whole:
            lines.append("Stretch — beyond the plan")
            for it in stretch:
                tag = "done" if it.status == "done" else "open"
                lines.append(
                    f"  {tag}: {it.id} — {it.title} "
                    f"({_status_word(deriv, it)}){_issue_suffix(it)}"
                )
        else:
            st_open = sum(1 for it in stretch if it.status != "done")
            lines.append(
                f"Stretch — beyond the plan: {st_open} open, "
                f"{len(stretch) - st_open} done"
            )
    pace = pace_lines(rm, today)
    if pace:
        lines.append("Pace (estimate)")
        lines += [f"  {ln}" for ln in pace]
    if not whole:
        lines.append(
            "one group or item in full: gameright doc roadmap "
            "show --id <id>; every open item: gameright doc "
            "roadmap list --all"
        )
    return _pass(
        lines, milestones=len(rm.milestones), pillars=len(rm.pillars),
        items=total, done=done, pen=pen_open, pen_done=pen_done,
    )


def _do_show(d: Derivation, target: str, today: date) -> Found:
    # `deriv` because the group branch's summary loop binds `d`
    # to a done-count, as in `_do_list`.
    deriv = d
    rm = d.rm
    if not target:
        counted = rm.counted_items()
        done, total = _counts(counted)
        lines = [
            f"mode: {rm.mode}",
            f"progress: {done} of {total} pieces done "
            f"({_pct(done, total)}%)",
        ]
        if rm.start:
            lines.append(f"start: {rm.start}")
        if rm.deadline:
            lines.append(f"deadline: {rm.deadline}")
        pen = rm.pen_items()
        if pen:
            open_n, done_n = _pen_split(rm)
            if done_n:
                lines.append(f"holding pen: {open_n} open ({done_n} done)")
            else:
                lines.append(f"holding pen: {open_n}")
        lines += pace_lines(rm, today)
        lines.append(f"file: {ROADMAP_REL}")
        return _pass(lines, id="")
    item = rm.item_by_id(target)
    if item is not None:
        gid = rm.group_id_of(item)
        lines = [
            f"id: {item.id}",
            f"title: {item.title}",
            f"{rm.group_noun}: {gid or '(holding pen)'}",
            f"status: {_status_word(deriv, item)}",
        ]
        if rm.is_stretch(item):
            via = "" if _truthy(item.stretch) or not gid else f" (via {gid})"
            lines.append(f"stretch: yes{via}")
        if item.issue:
            lines.append(f"issue: #{item.issue}")
        lab = d.labels.get(item.id)
        if lab is not None:
            for family in roadmap_labels.FAMILIES:
                if family in lab.disputed:
                    rivals = ", ".join(lab.disputed[family])
                    lines.append(
                        f"{family}: disputed — cited issues "
                        f"disagree ({rivals})"
                    )
                elif lab.value(family):
                    lines.append(f"{family}: {lab.value(family)}")
            if lab.triage_state == "gated":
                lines.append(
                    f"gate: {lab.gate}" if lab.gate
                    else "gate: (unnamed — no `needs:` field on the item)"
                )
        markers = _resource_markers(deriv, item)
        if markers:
            lines.append(
                "resources: " + ", ".join(markers)
                + " (the cited issues' `needs:` labels — resource"
                " markers, not the item's `needs:` field)"
            )
        row = deriv.rows.get(item.id)
        if row is not None:
            if row.slug:
                lines.append(f"row: {row.slug} ({row.kind_name()})")
                if row.satellites:
                    lines.append(
                        "row satellites: " + ", ".join(row.satellites)
                    )
            else:
                lines.append(
                    "row: (none — no measured or recorded row)"
                )
        door = deriv.doors.get(item.id)
        if door is not None and door.name:
            lines.append(f"door: {door.name} ({door.kind_name()})")
            if door.satellites:
                lines.append(
                    "door satellites: " + ", ".join(door.satellites)
                )
        elif (
            row is not None and row.slug and deriv.join is not None
            and deriv.join.declared
        ):
            joined = deriv.join.doors_for(row.slug)
            if joined:
                lines.append(
                    f"door: {', '.join(joined)} (via the row join "
                    "in design/routes.yaml)"
                )
            elif row.slug in deriv.join.doorless:
                lines.append(
                    "door: (none — the row is declared doorless "
                    "in design/routes.yaml)"
                )
            else:
                lines.append(
                    "door: (none declared — design/routes.yaml "
                    f"declares no join for row {row.slug})"
                )
        if (
            door is not None and door.exception and not door.name
            and not (row is not None and row.slug)
        ):
            lines.append(f"area: none — {door.exception}")
        if item.manual:
            lines.append(f"manual: {item.manual}")
        if item.ahead:
            lines.append(f"ahead: {item.ahead}")
        if item.needs:
            lines.append(f"needs: {item.needs}")
        if item.group:
            lines.append(f"group: {item.group}")
        if item.want:
            lines.append(f"want: {item.want}")
        lines.append(f"file: {ROADMAP_REL}")
        return _pass(lines, id=item.id)
    g = rm.group_by_id(target)
    if g is not None:
        items = rm.items_of_group(g.id)
        d, t = _group_counts(rm, items)
        state = STATE_LABELS[_group_state(rm, items)]
        lines = [f"{g.id} — {g.title}: {d} of {t} done ({state})"]
        if _truthy(g.stretch):
            lines.append("stretch: yes")
        if g.by:
            lines.append(f"by: {g.by}")
        for it in items:
            suffix = " — stretch" if rm.is_stretch(it) else ""
            lines.append(
                f"  {it.id} — {it.title} ({_status_word(deriv, it)}){suffix}"
            )
        return _pass(lines, id=g.id)
    known = ", ".join(
        [it.id for it in rm.items]
        + [mm.id for mm in rm.milestones]
        + [pp.id for pp in rm.pillars]
    ) or "none"
    raise _Refused(f"no item, milestone or pillar {target}; ids: {known}.")
