from __future__ import annotations
from .vocabulary import _WORKER_CLOSE, norm_type, ts_ms


class LifecycleBook:
    """One worker's lifecycles under the fold's matching
    (#1222), kept as a standalone book (GR #1419).

    The fold's ``_lifecycle`` is the same rules over its own
    worker record; this book is those rules with no fold
    around them, for a reader that holds one worker's
    movements and must judge the next one in the act — the
    publish intake judging a finish against the starts the
    journal already holds. ``apply`` carries one movement
    (its item key — ``""`` for a ref-less movement — its
    normalized kind, and its moment) and returns the
    movement's reading: the key it landed on, and for a
    finish, whether a start stood open under the key it
    landed on at its moment, and the form of its failure
    where none stood:

    - ``mis-keyed`` — a start stands open under another key:
      the finish was keyed away from its own start.
    - ``duplicate`` — the key's lifecycle already finished:
      a second finish for a closed lifecycle.
    - ``orphan`` — no lifecycle stands under the key at all.

    The adoption rules are the fold's: a keyed movement
    adopts a standing ref-less lifecycle, and a ref-less
    finish closes the worker's latest standing lifecycle.
    """

    def __init__(self) -> None:
        self.lifecycles: dict[str, dict] = {}

    def apply(self, lk: str, n: str, at: float) -> dict:
        lifecycles = self.lifecycles
        if lk and "" in lifecycles:
            loose = lifecycles[""]
            if loose["last"] == "worker started" and lk not in lifecycles:
                lifecycles[lk] = loose
                del lifecycles[""]
            elif loose["last"] == "worker started" and \
                    n in _WORKER_CLOSE and \
                    lifecycles.get(lk, {}).get("last") != "worker started":
                lk = ""
        if not lk and n in _WORKER_CLOSE:
            standing_key = None
            standing_at = -1.0
            for key, lc in lifecycles.items():
                if lc["last"] == "worker started" and lc["at"] >= standing_at:
                    standing_key, standing_at = key, lc["at"]
            if standing_key is not None:
                lk = standing_key
        prev = lifecycles.get(lk)
        standing = None
        form = None
        if n in _WORKER_CLOSE:
            standing = prev is not None and prev["last"] == "worker started"
            if not standing:
                if any(lc["last"] == "worker started"
                       for lc in lifecycles.values()):
                    form = "mis-keyed"
                elif prev is not None:
                    form = "duplicate"
                else:
                    form = "orphan"
        if prev is None or at >= prev["at"]:
            started_at = prev["startedAt"] if prev else None
            segment_at = prev["segmentAt"] if prev else None
            if n == "worker started":
                if prev is None or prev["last"] in _WORKER_CLOSE:
                    started_at, segment_at = at, at
                else:
                    started_at = started_at if (
                        started_at is not None and started_at < at) else at
                    segment_at = at
            lifecycles[lk] = {
                "last": n, "at": at, "startedAt": started_at,
                "segmentAt": segment_at,
                "phase": prev["phase"] if prev else "",
                "door": prev["door"] if prev else "",
            }
        return {"key": lk, "standing_start": standing, "form": form}

    def open_keys(self) -> list[str]:
        """The keys whose lifecycle stands open in this book."""
        return [k for k, lc in self.lifecycles.items()
                if lc["last"] == "worker started"]


def note_gpu(jobs: dict, alias: dict, idle, read, e: dict):
    """One event's GPU step, the fold's own.

    ``jobs`` and ``alias`` are mutated. The returned idle
    and queue read are what stand after the event. An event
    that is not ``gpu.*`` leaves them unchanged.
    """
    raw_type = str(e.get("type") or "").replace("_", ".")
    if not raw_type.startswith("gpu."):
        return idle, read
    gr = e.get("refs") or {}
    gn = norm_type(e.get("type"))
    if gn == "tenant idle":
        idle = e
    if gn in ("queue unreadable", "queue readable"):
        nxt = {"state": "unreadable"
               if gn == "queue unreadable" else "readable",
               "at": e.get("occurred_at"),
               "summary": e.get("summary") or ""}
        if read is None or ts_ms(nxt["at"]) >= ts_ms(read.get("at")):
            read = nxt
    if gr.get("job_id"):
        _apply_gpu_job(jobs, alias, e, gr)
    return idle, read


def _apply_gpu_job(jobs: dict, alias: dict, e: dict, gr: dict) -> None:
    # One feeder entry is one work across the queue's
    # surfaces (#1179): the entry id is the work's key
    # wherever a movement carries it; an alias learned
    # late moves a job first keyed by its job id onto
    # its entry, field by field.
    jkey = gr.get("feeder_entry") or \
        alias.get(gr["job_id"]) or gr["job_id"]
    if gr.get("feeder_entry"):
        alias[gr["job_id"]] = gr["feeder_entry"]
        if gr["job_id"] != jkey and gr["job_id"] in jobs:
            first = jobs.pop(gr["job_id"])
            if jkey not in jobs:
                jobs[jkey] = first
            else:
                keep = jobs[jkey]
                for k in ("queuedAt", "startedAt", "endedAt"):
                    if keep[k] is None:
                        keep[k] = first[k]
                if first["status"] == "ended" or (
                        first["status"] == "running" and
                        keep["status"] == "queued"):
                    keep["status"] = first["status"]
    job = jobs.get(jkey)
    if job is None:
        job = {"id": jkey, "title": gr.get("job_title") or gr["job_id"],
               "cls": gr.get("job_class") or "",
               "issue": gr.get("issue") or "", "status": "queued",
               "queuedAt": None, "startedAt": None, "endedAt": None,
               "stagedNext": None,
               "feederEntry": gr.get("feeder_entry") or None}
        jobs[jkey] = job
    gn = norm_type(e.get("type"))
    if gr.get("job_title"):
        job["title"] = gr["job_title"]
    if gr.get("job_class"):
        job["cls"] = gr["job_class"]
    if gr.get("issue"):
        job["issue"] = gr["issue"]
    if gr.get("feeder_entry"):
        job["feederEntry"] = gr["feeder_entry"]
    if gr.get("staged_next"):
        job["stagedNext"] = gr["staged_next"]
    if gn == "job queued" and job["status"] == "queued":
        if not job["queuedAt"]:
            job["queuedAt"] = ts_ms(e.get("occurred_at"))
        if gr.get("queue_surface") == "done":
            job["status"] = "finished"
    elif gn == "job started":
        job["status"] = "running"
        job["startedAt"] = ts_ms(e.get("occurred_at"))
    elif gn in ("job finished", "job failed", "job retracted"):
        job["status"] = ("finished" if gn == "job finished"
                         else "failed" if gn == "job failed"
                         else "retracted")
        job["endedAt"] = ts_ms(e.get("occurred_at"))


def gpu_channel(jobs: dict, read) -> tuple:
    """finish()'s channel read over the jobs map.

    The tenant is the running job whose start no finish has
    matched, the latest start winning. Staged jobs are the
    queued set plus the tenant's staged-next where it
    resolves to a job the map carries. An unreadable queue
    read clears the tenant and the staged set and claims
    neither rest nor held.
    """
    tenant = None
    for j in jobs.values():
        if j["status"] == "running" and (
                tenant is None or
                (j["startedAt"] or 0) > (tenant["startedAt"] or 0)):
            tenant = j
    staged = [j for j in jobs.values() if j["status"] == "queued"]
    if tenant is not None and tenant["stagedNext"]:
        for j in jobs.values():
            if (j["id"] == tenant["stagedNext"] or
                    j["feederEntry"] == tenant["stagedNext"]) and \
                    j["status"] != "running" and \
                    all(j is not s for s in staged):
                staged.append(j)
    staged.sort(key=lambda j: j["queuedAt"] or 0)
    if read is not None and read.get("state") == "unreadable":
        return None, [], False, False
    rest = tenant is None and not staged
    held = tenant is None and bool(staged)
    return tenant, staged, rest, held


def gpu_section(jobs: dict, idle, read) -> dict:
    """The page's gpu record from a stepped channel.

    The tenant and the staged jobs are named by their map
    key, not the job's own id field: an alias learned late
    moves a job onto its feeder entry's key while the job's
    id stands as it was first keyed (#1179).
    """
    tenant, staged, rest, held = gpu_channel(jobs, read)
    key_of = {id(job): key for key, job in jobs.items()}
    return {
        "jobs": {key: dict(job) for key, job in jobs.items()},
        "tenant": key_of[id(tenant)] if tenant else None,
        "staged": [key_of[id(job)] for job in staged],
        "idle": ({"occurred_at": idle.get("occurred_at"),
                  "summary": idle.get("summary") or ""}
                 if idle is not None else None),
        "rest": rest,
        "held": held,
        "queueRead": read,
    }
