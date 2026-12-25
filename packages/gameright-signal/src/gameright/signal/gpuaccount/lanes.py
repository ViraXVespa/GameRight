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
