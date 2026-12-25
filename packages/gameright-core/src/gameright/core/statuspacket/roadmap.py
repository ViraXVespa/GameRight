from __future__ import annotations
import copy
from datetime import date, datetime, timezone
from .derivation import _derive_item_states
from .roadmapparse import _parse_roadmap_subset, _truthy
from .pace import _pace


def roadmap_summary(
    text: str,
    today: date,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
    head: dict | None = None,
) -> tuple[dict | None, str]:
    """(section, problem) for one roadmap source's text.

    The counting mirrors the roadmap model: an item's group is its
    ``pillar:`` in pillar mode, its ``milestone:`` otherwise; an
    item is stretch when it or its group is marked; the counted
    total is the plan (assigned, non-stretch), with stretch joining
    once every plan item is done (the stretch phase); pen items
    never count.

    The states counted are DERIVED, like the model's (#260,
    #264): an item citing issues takes its state from
    ``issue_states`` — the run's own live read of the repo's
    issues, {number: state} — a ``manual:`` item keeps its
    declared (stored) state, and an item citing nothing has
    nothing to derive. A cited item carrying ``ahead:`` stated
    evidence whose stored status stands ahead of the board's
    derivation keeps its stored status (#757) and is named in
    the derivation entry's ``ahead`` list rather than
    ``changed``; a stored ``done`` is never honored over an
    open cited issue. The section then carries a ``derivation``
    entry: ``{"state": "live", "changed": [...]}`` naming the
    items whose derived state differs from the stored fallback,
    or ``{"state": "source-state", "reason": ...}`` when the
    derivation could not run — no board read stands behind the
    summary (``issue_states`` is None, the checkout transport),
    or a cited issue is missing from the read (a partial read is
    no read: the whole derivation degrades, never half of it).
    A roadmap citing no issues carries no ``derivation`` entry —
    there is nothing to derive and nothing to confess, exactly
    as the doc surfaces print no derivation line for one.

    A caller standing on a stored run stamp (issue #875) passes
    it as ``stamp`` with the source identity it read the text
    at as ``head``: when the stamp's head and its citation
    fingerprint — each cited number's state in the board read,
    or *uncovered* — both match this run's, the stamped per-item
    outcomes and derivation entry are applied and the entry
    names the reuse (``reused_stamp``), instead of the
    derivation running again over identical inputs. Either way,
    when ``head`` is given the section carries a ``stamp``
    entry — the head, the fingerprint, the per-item outcomes,
    and whether they were reused — for the caller to persist
    as the repo's new stamp."""
    parsed, problem = _parse_roadmap_subset(text.split("\n"))
    if problem:
        return None, problem
    mode_value = parsed["mode"]
    start_s = parsed["start"]
    deadline_s = parsed["deadline"]
    groups = parsed["groups"]
    items = parsed["items"]

    derivation, outcomes, stamp_reused, fingerprint = _derive_item_states(
        items, issue_states, stamp, head
    )
    mode = "pillars" if mode_value == "pillars" else "milestones"
    group_key = "pillar" if mode == "pillars" else "milestone"
    by_id = {g["id"]: g for g in groups}

    def is_stretch(it: dict) -> bool:
        if _truthy(it["stretch"]):
            return True
        group = by_id.get(it[group_key])
        return group is not None and _truthy(group["stretch"])

    assigned = [it for it in items if it[group_key]]
    pen = [it for it in items if not it[group_key]]
    plan = [it for it in assigned if not is_stretch(it)]
    stretch = [it for it in assigned if is_stretch(it)]
    stretch_phase = all(it["status"] == "done" for it in plan)
    counted = assigned if stretch_phase else plan
    done = sum(1 for it in counted if it["status"] == "done")
    total = len(counted)
    summary: dict = {
        "mode": mode,
        "done": done,
        "total": total,
        "percent": int(100 * done / total + 0.5) if total else 0,
        "holding_pen": {
            "items": len(pen),
            "done": sum(1 for it in pen if it["status"] == "done"),
        },
        "stretch": {
            "items": len(stretch),
            "done": sum(1 for it in stretch if it["status"] == "done"),
            "phase": stretch_phase,
        },
    }
    if derivation is not None:
        summary["derivation"] = derivation
    if head is not None:
        # The run stamp's packet face (issue #875): the head
        # the derivation stands on, the citation fingerprint
        # and per-item outcomes it produced (or reused), and
        # the run time it was born at — this run's, filled in
        # by the caller, when fresh; the stamp's own when
        # reused, so the packet names the run its figures
        # actually rest on.
        summary["stamp"] = {
            "run_at": stamp["run_at"] if stamp_reused else None,
            "head": head,
            "citations": fingerprint or {},
            "items": outcomes,
            "reused": stamp_reused,
        }
    if start_s:
        summary["start"] = start_s
    if deadline_s:
        summary["deadline"] = deadline_s
    pace = _pace(start_s, deadline_s, done, total, today)
    if pace is not None:
        summary["pace"] = pace
    return summary, ""
