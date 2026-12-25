from __future__ import annotations
from .lanes import CLASSES, _LANE_GAP, _PROGRESS_GAP, _fold


def compute_account(events, window_start: float, window_end: float,
                    read_at: float, queue_jobs=None, queue_results=None,
                    standing_queued=None) -> dict:
    """The GPU lane's account over [window_start, window_end),
    read at read_at. ``events`` are the journal's events in
    journal order (Event objects or envelope dicts).
    ``queue_jobs`` / ``queue_results`` optionally map a job id
    to the queue's job / result record (a record object or its
    raw dict) — the lane and result-stamp source.
    ``standing_queued`` optionally names the entry/job ids the
    queue's current record still carries as staged or pending,
    telling a live wait from a departed one."""
    works, reconciled = _fold(events, queue_jobs, queue_results)
    ws, we = float(window_start), float(window_end)
    gaps = [_PROGRESS_GAP] + ([] if queue_jobs is not None
                              else [_LANE_GAP])
    card, not_card = [], []
    for work in works.values():
        for run in work.runs:
            start, end = max(run["start"], ws), \
                we if run["end"] is None else min(run["end"], we)
            if end > start:
                (not_card if work.lane == "cpu" else card).append(
                    {"work": work, "start": start, "end": end,
                     "standing": run["end"] is None or run["end"] > we})
    points = sorted({ws, we} | {r["start"] for r in card}
                    | {r["end"] for r in card})
    totals = {name: 0.0 for name in CLASSES}
    totals["idle"] = 0.0
    by_issue: dict[str, float] = {}
    shadowed: dict[str, float] = {}
    idle_spans: list[dict] = []
    segments = []  # (start, end, tenant run or None)
    for a, b in zip(points, points[1:]):
        if b <= a:
            continue
        covering = [r for r in card if r["start"] <= a and r["end"] >= b]
        tenant = max(covering, key=lambda r: r["start"], default=None)
        segments.append((a, b, tenant))
        if tenant is None:
            totals["idle"] += b - a
            if idle_spans and idle_spans[-1]["to"] == a:
                idle_spans[-1]["to"] = b
            else:
                idle_spans.append({"from": a, "to": b})
            continue
        totals[tenant["work"].cls] += b - a
        if tenant["work"].cls == "productive":
            name = tenant["work"].issue or "(no issue named)"
            by_issue[name] = by_issue.get(name, 0.0) + (b - a)
        for run in covering:
            if run is not tenant:
                shadowed[run["work"].key] = \
                    shadowed.get(run["work"].key, 0.0) + (b - a)

    def cause_spans(work, w_from, w_to):
        spans, total = [], 0.0
        for a, b, tenant in segments:
            lo, hi = max(a, w_from), min(b, w_to)
            if hi <= lo:
                continue
            if any(s["at"] <= hi for s in work.stalls):
                cause = "chain-stalled"
            elif tenant is not None:
                cause = f"behind tenant {tenant['work'].title or tenant['work'].job_id}"
            else:
                cause = "card idle"
            if spans and spans[-1]["cause"] == cause \
                    and spans[-1]["to"] == lo:
                spans[-1]["to"] = hi
            else:
                spans.append({"from": lo, "to": hi, "cause": cause})
            total += hi - lo
        return spans, total

    waiting, waiting_seconds = [], 0.0
    standing_line, departed = [], 0
    for work in works.values():
        if work.cls != "productive" or work.lane == "cpu" \
                or work.queued_at is None:
            continue
        start_at = min((r["start"] for r in work.runs), default=None)
        if start_at is not None:
            w_from, w_to = max(work.queued_at, ws), min(start_at, we)
            if w_to > w_from:
                spans, total = cause_spans(work, w_from, w_to)
                waiting.append({"title": work.title, "issue": work.issue,
                                "job_id": work.job_id, "spans": spans})
                waiting_seconds += total
        elif work.queued_at >= ws:
            stands = standing_queued is None or work.key in standing_queued \
                or work.job_id in standing_queued
            if not stands:
                departed += 1
                continue
            spans, total = cause_spans(work, work.queued_at, we)
            waiting.append({"title": work.title, "issue": work.issue,
                            "job_id": work.job_id, "spans": spans})
            waiting_seconds += total
        elif standing_queued is None or work.key in standing_queued \
                or work.job_id in standing_queued:
            standing_line.append({"title": work.title,
                                  "issue": work.issue,
                                  "queued_at": work.queued_at,
                                  "stalled": bool(work.stalls)})
        else:
            departed += 1
    tenancies = [{
        "title": r["work"].title, "issue": r["work"].issue,
        "job_id": r["work"].job_id, "cls": r["work"].cls,
        "lane": r["work"].lane, "from": r["start"], "to": r["end"],
        "seconds": r["end"] - r["start"], "standing": r["standing"],
        "shadowed_seconds": shadowed.get(r["work"].key, 0.0),
        "repeats": r["work"].repeats}
        for r in sorted(card, key=lambda r: r["start"])]
    completions = sorted(({
        "title": w.title, "issue": w.issue, "cls": w.cls,
        "status": c["status"], "exit_code": c["exit_code"],
        "reason": c["reason"], "at": c["at"],
        "seconds": c["at"] - c["start"] if c["start"] is not None
        else None}
        for w in works.values() if w.lane != "cpu"
        for c in w.completions if ws <= c["at"] <= we),
        key=lambda c: c["at"])
    if any(c["seconds"] is None for c in completions):
        gaps.append(
            "start gap: a terminal record in the window carries no "
            "start in the journal and no result record stands — its "
            "completion stands above; its tenancy is not accounted")
    return {
        "read_at": read_at, "window": {"from": ws, "to": we},
        "card": {"productive": totals["productive"],
                 "background": totals["verification"],
                 "unclassified": totals["unclassified"],
                 "idle": totals["idle"], "seconds": we - ws},
        "productive_by_issue": by_issue, "tenancies": tenancies,
        "completions": completions, "waiting": waiting,
        "waiting_seconds": waiting_seconds, "idle_spans": idle_spans,
        "standing_waits": standing_line, "departed_waits": departed,
        "reconciled": reconciled,
        "not_the_card": [{"title": r["work"].title,
                          "issue": r["work"].issue,
                          "seconds": r["end"] - r["start"],
                          "lane": r["work"].lane}
                         for r in sorted(not_card,
                                         key=lambda r: r["start"])],
        "gaps": gaps}
