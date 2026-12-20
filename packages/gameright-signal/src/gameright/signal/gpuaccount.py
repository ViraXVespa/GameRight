"""The GPU lane's account (issue #1330): a computed fold
over the journal's gpu.* events, in metrics.py's shape — a
pure compute over the record plus a render — replacing the
hand tally desks assembled from queue records.

The form, stated whole (the consumer coordinates on this):

* **The window is the read's own statement.** The account
  folds [from, to), read at a stated moment; every figure
  carries the window. Whole-window folds only: a report
  wanting a delta takes two adjacent windows.
* **The card account partitions the window.** Each second
  is attributed once: to the tenant holding the card (by
  its purpose class), or to idle. The classes are the
  adapter's derivation: productive (issue work),
  verification (background — smoke included — always its
  own line, never summed into productive), unclassified
  (never silently productive). Productive time is named
  by issue.
* **Tenancy rests on the job's own record.** A run holds
  the card from its start to its terminal event. Where
  the queue's result record stands for a job, the
  runner's own stamps govern its final run — the journal
  carries movements whose stamps can disagree with the
  runner's, and terminals that never landed at all — and
  every reconciliation is counted in the account, never
  silent. Two runs claiming one span: the later start
  holds the card (the state fold's tenant rule); the
  shadowed span is named per job, never double-counted.
  A run standing at the window's end is stated standing.
* **Waiting is the work axis, not the card axis.** A
  productive work's waiting runs from its queueing to its
  start, split at the card's boundaries: behind the
  tenant holding the card (named), chain-stalled where a
  gpu.chain_stalled fired for it (the declared cause
  wins), or card idle. A work queued inside the window
  and not yet started accrues to the window's end on the
  same split. A work queued before the window and still
  unstarted is named in a standing line with its
  queueing time, not accrued — the record cannot date
  its departure (a superseded entry and a live wait
  stand alike in it), and the account says so rather
  than charging the window for both.
* **The queue's records are the fold's second source**
  for the facts the journal does not carry: a job's lane
  (the shared done record journals CPU-lane jobs through
  the adapter's catch-up chain as gpu.* events; the lane
  stands only in the job's queue record) and the result
  stamps above. Given queue records (the live read's
  snapshot shape), non-GPU jobs leave the card account
  and stand under their own line. Without them the
  account names the conflation as a gap rather than
  overstating the card in silence.
* **Named gaps, never estimates.** No gpu.* event
  carries a job's progress (units completed, last
  output), and no queue record the shipped sources read
  carries it either — it lives in job log files. A
  standing tenancy is stated by duration and start
  evidence only: working and wedged are not
  distinguishable from this record, and the account says
  so on every read. A terminal event with no start in
  the journal and no result record standing (a closing
  derivation, #1419) is named the same way: its
  completion stands, its tenancy is not accounted.
* **No prices, no verdicts.** The account counts the
  lane's time by class; it never prices time and never
  grades the work.
"""

from __future__ import annotations

from datetime import datetime, timezone

CLASSES = ("productive", "verification", "unclassified")
_PROGRESS_GAP = (
    "progress gap: no gpu.* event and no queue record the shipped "
    "sources read carries a job's units completed or last-output "
    "time (they live in job log files) — a standing tenancy is "
    "stated by duration and start evidence only; working and "
    "wedged are not distinguishable from this record")
_LANE_GAP = (
    "lane gap: no queue records were given, and the journal does "
    "not carry a job's lane — CPU-lane jobs journaled through the "
    "shared done record's catch-up chain stand in this account "
    "as if they held the card; the queue's records separate them")


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%SZ")


def _dur(seconds: float) -> str:
    total = int(round(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{total}s ({hours}h{minutes:02d}m{secs:02d}s)"
    if minutes:
        return f"{total}s ({minutes}m{secs:02d}s)"
    return f"{total}s"


def _stamp(value) -> float | None:
    """An epoch from a float, an epoch-shaped number, or an
    ISO stamp (naive read as the queue host's offset-free
    stamps are read by the queue model: local-naive stamps
    carry their offset in this record; a bare one is UTC)."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        stamp = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.timestamp()


class _Work:
    """One feeder entry's work (the state fold's keying: the
    entry id wherever a movement carries it, else the job id)."""

    def __init__(self, key: str):
        self.key, self.job_id, self.title, self.issue = key, "", "", ""
        self.cls, self.lane = "unclassified", None
        self.queued_at: float | None = None
        self.runs: list[dict] = []        # {start, end}
        self.completions: list[dict] = []
        self.stalls: list[dict] = []
        self.repeats = 0


def _record(raw) -> dict:
    return getattr(raw, "raw", raw) or {}


def _lane_of(work: _Work, queue_jobs) -> str | None:
    """The job's lane from its queue record (its declared
    class), or None where no record was given or stands."""
    if not queue_jobs:
        return None
    record = queue_jobs.get(work.job_id) or queue_jobs.get(work.key)
    if record is None:
        return None
    raw = _record(record)
    return raw.get("class_effective") or raw.get("class")


def _reconcile(work: _Work, queue_results, counts: dict) -> None:
    """Govern the work's final run by its result record (the
    runner's own stamps), where one stands: close a run the
    journal never closed, supply a run the journal never
    started, restamp a run whose journal stamps disagree.
    Each act is counted, never silent."""
    if not queue_results:
        return
    result = queue_results.get(work.job_id)
    if result is None:
        return
    raw = _record(result)
    start = _stamp(raw.get("started_at"))
    end = _stamp(raw.get("finished_at"))
    if start is None or end is None:
        return
    if not work.runs:
        work.runs.append({"start": start, "end": end})
        counts["start_supplied"] += 1
        for comp in work.completions:
            if comp["start"] is None:
                # A derivation's completion: its moment is the
                # runner's finish, not the derivation's.
                comp["start"], comp["at"] = start, end
    else:
        run = work.runs[-1]
        journal_start = run["start"]
        if run["end"] is None:
            run["end"] = end
            counts["closed_from_result"] += 1
        if abs(run["start"] - start) > 1.0 or abs(run["end"] - end) > 1.0:
            run["start"], run["end"] = start, end
            counts["restamped"] += 1
        for comp in work.completions:
            if comp["start"] == journal_start:
                # The final run's completion: its span and its
                # moment are the run's own, under the runner's
                # stamps that govern it.
                comp["start"], comp["at"] = start, end
    if not work.completions:
        work.completions.append({
            "at": end, "status": raw.get("status") or "",
            "exit_code": raw.get("exit_code"),
            "reason": raw.get("reason"), "start": start})


def _fold(events, queue_jobs, queue_results):
    works: dict[str, _Work] = {}
    alias: dict[str, str] = {}
    counts = {"closed_from_result": 0, "start_supplied": 0,
              "restamped": 0}

    def work_for(refs: dict) -> _Work:
        job_id = refs.get("job_id") or ""
        entry = refs.get("feeder_entry") or ""
        key = entry or alias.get(job_id) or job_id
        if entry and job_id:
            alias[job_id] = entry
            first = works.pop(job_id, None) if job_id != key else None
            if first is not None:
                keep = works.get(key)
                if keep is None:
                    first.key = key
                    works[key] = first
                    return first
                keep.runs = sorted(first.runs + keep.runs,
                                   key=lambda r: r["start"])
                keep.completions += first.completions
                keep.stalls += first.stalls
                keep.repeats += first.repeats
                if first.queued_at is not None and (
                        keep.queued_at is None
                        or first.queued_at < keep.queued_at):
                    keep.queued_at = first.queued_at
                return keep
        return works.setdefault(key, _Work(key))

    for raw in events:
        kind = str(getattr(raw, "type", None)
                   or (raw.get("type") if isinstance(raw, dict) else "")
                   or "")
        if not kind.startswith("gpu.") or kind == "gpu.tenant_idle":
            continue  # tenant_idle is a condition, corroboration only
        event = raw.to_dict() if hasattr(raw, "to_dict") else dict(raw)
        refs = event.get("refs") or {}
        at = float(event.get("occurred_at") or 0.0)
        work = work_for(refs)
        work.job_id = refs.get("job_id") or work.job_id
        work.title = refs.get("job_title") or work.title
        work.issue = refs.get("issue") or work.issue
        if refs.get("job_class") in CLASSES:
            work.cls = refs["job_class"]
        if kind == "gpu.job_queued":
            if work.queued_at is None or at < work.queued_at:
                work.queued_at = at
        elif kind in ("gpu.job_started", "gpu.job_repeating"):
            if kind == "gpu.job_repeating":
                work.repeats += 1
                if work.runs and work.runs[-1]["end"] is None:
                    work.runs[-1]["end"] = \
                        refs.get("prior_finished_at") or at
            elif work.runs and work.runs[-1]["end"] is None:
                work.runs[-1]["end"] = at  # reopened, no terminal
            work.runs.append({"start": at, "end": None})
        elif kind in ("gpu.job_finished", "gpu.job_failed"):
            run = work.runs[-1] if work.runs else None
            if run is not None and run["end"] is None:
                run["end"] = at
            work.completions.append({
                "at": at, "status": refs.get("result_status") or
                ("succeeded" if kind == "gpu.job_finished" else "failed"),
                "exit_code": refs.get("exit_code"),
                "reason": refs.get("reason"),
                "start": run["start"] if run else None})
        elif kind == "gpu.chain_stalled":
            work.stalls.append({"at": at, "route": refs.get("route"),
                                "window_minutes":
                                    refs.get("window_minutes")})
    for work in works.values():
        work.lane = _lane_of(work, queue_jobs)
        _reconcile(work, queue_results, counts)
    return works, counts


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


def render_account(account: dict) -> list[str]:
    win = account["window"]
    lines = [f"GPU lane account — window {_iso(win['from'])} to "
             f"{_iso(win['to'])} (read {_iso(account['read_at'])})"]
    card = account["card"]
    lines.append(f"productive: {_dur(card['productive'])}")
    for issue, seconds in sorted(account["productive_by_issue"].items(),
                                 key=lambda kv: -kv[1]):
        lines.append(f"  {issue}: {_dur(seconds)}")
    lines.append(f"background (verification): {_dur(card['background'])}")
    lines.append(f"unclassified: {_dur(card['unclassified'])}")
    lines.append(f"idle: {_dur(card['idle'])}")
    held = sum(card[k] for k in
               ("productive", "background", "unclassified", "idle"))
    lines.append(f"partition: {_dur(held)} of {_dur(card['seconds'])}")
    for t in account["tenancies"]:
        lines.append(
            f"tenant {_iso(t['from'])}–{_iso(t['to'])}: "
            f"{t['title'][:60]} [{t['cls']}"
            f"{' ' + t['issue'] if t['issue'] else ''}] "
            f"{_dur(t['seconds'])}, "
            f"{'standing' if t['standing'] else 'ended'}")
        if t["shadowed_seconds"]:
            lines.append(f"  shadowed {_dur(t['shadowed_seconds'])}: "
                         "its own record claims time the card gives "
                         "to a later start")
        if t["repeats"]:
            lines.append(f"  repeating: {t['repeats']} recurrence(s) "
                         "after a terminal record")
    for c in account["completions"]:
        span = _dur(c["seconds"]) if c["seconds"] is not None \
            else "duration not in the journal"
        lines.append(
            f"completed {_iso(c['at'])}: {c['title'][:60]} — "
            f"{c['status']}"
            f"{'' if c['exit_code'] is None else f' (exit {c['exit_code']})'}"
            f"{': ' + c['reason'] if c['reason'] else ''}, {span}")
    for w in account["waiting"]:
        for span in w["spans"]:
            lines.append(
                f"waiting {_iso(span['from'])}–{_iso(span['to'])}: "
                f"{w['title'][:60]}"
                f"{' ' + w['issue'] if w['issue'] else ''} — "
                f"{span['cause']}, {_dur(span['to'] - span['from'])}")
    if account["waiting"]:
        lines.append(f"waiting total: {_dur(account['waiting_seconds'])}")
    for s in account["standing_waits"]:
        lines.append(
            f"still queued (not accrued): {s['title'][:60]}"
            f"{' ' + s['issue'] if s['issue'] else ''} — queued "
            f"{_iso(s['queued_at'])}"
            f"{', chain-stalled on its route' if s['stalled'] else ''}; "
            "the record cannot date its departure")
    if account["departed_waits"]:
        lines.append(
            f"departed unjournaled: {account['departed_waits']} "
            "productive work(s) queued and never started, no longer "
            "standing in the queue's record — their waiting is "
            "not accounted")
    for n in account["not_the_card"]:
        lines.append(f"not the card ({n['lane']} lane): "
                     f"{n['title'][:60]} {_dur(n['seconds'])} — "
                     "journaled through the shared done record; "
                     "the card never held it")
    rec = account["reconciled"]
    if any(rec.values()):
        lines.append(
            "reconciled against the queue's result records: "
            f"{rec['closed_from_result']} run(s) the journal never "
            f"closed, {rec['start_supplied']} run(s) it never "
            f"started, {rec['restamped']} run(s) restamped to the "
            "runner's own stamps")
    lines += [f"gap: {gap}" for gap in account["gaps"]]
    return lines
