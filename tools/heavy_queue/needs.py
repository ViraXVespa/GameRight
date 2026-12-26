from .home import all_jobs, load_job, locked, now_iso, save_job
from .journal import append_journal, job_desk, stop_pid


def _event_worker(event):
    for key in ("worker_id", "worker"):
        if event.get(key):
            return str(event[key])
    refs = event.get("refs") or {}
    if isinstance(refs, dict) and refs.get("landing_worker"):
        return str(refs["landing_worker"])
    return ""


def _event_pr(event):
    refs = event.get("refs") if isinstance(event.get("refs"), dict) else {}
    pr = refs.get("pr")
    repo = event.get("repo") or ""
    if pr is None:
        record = event.get("source_record") or {}
        pull = record.get("pull_request") if isinstance(record, dict) else None
        if isinstance(pull, dict) and pull.get("number") is not None:
            pr = pull.get("number")
    if pr is None:
        return repo, None
    return str(repo), pr


def _need_matches(need, repo, pr):
    if need is None or pr is None:
        return False
    text = str(need).strip()
    pr_s = str(pr)
    if repo and text == f"{repo}#{pr_s}":
        return True
    mark = f"#{pr_s}"
    if text.endswith(mark):
        named = text[: -len(mark)]
        if not repo:
            return named == ""
        if named in (repo, repo.split("/")[-1]):
            return True
    return text in {pr_s, f"#{pr_s}", f"pr:{pr_s}", f"pr #{pr_s}"}


def landing_selection(event):
    """The jobs one landing closes, and the cause each record
    will carry. None when the event is not a landing the tie
    reads."""
    if not isinstance(event, dict):
        return None
    etype = event.get("type") or ""
    worker = _event_worker(event)
    repo, pr = _event_pr(event)
    open_jobs = [j for j in all_jobs()
                 if j.get("status") in ("waiting", "running")]
    chosen = []
    if etype == "pr.merged":
        if pr is None:
            return None
        named = f"{repo}#{pr}" if repo else f"#{pr}"
        cause = f"need closed: {named} merged"
        for job in open_jobs:
            if not _need_matches(job.get("need"), repo, pr):
                continue
            if worker and job.get("worker_id") != worker:
                continue
            chosen.append((job["id"], cause))
        return chosen
    if etype == "worker.finished":
        if not worker:
            return None
        for job in open_jobs:
            if job.get("worker_id") != worker:
                continue
            cause = f"seat dissolved: worker {worker}"
            if job.get("need"):
                cause = f"{cause} (need {job['need']})"
            chosen.append((job["id"], cause))
        return chosen
    return None


def cancel_jobs(pairs):
    """Cancel each (job id, cause). A waiting job never starts.
    A running job is stopped after its record names the cause.
    Caller must not already hold the lock."""
    kills = []
    cancelled = []
    with locked():
        for job_id, cause in pairs:
            job = load_job(job_id)
            if job is None or job.get("status") not in ("waiting", "running"):
                continue
            running = job.get("status") == "running"
            stamp = now_iso()
            job["status"] = "cancelled"
            job["cancel_cause"] = cause
            job["cancelled_at"] = stamp
            job["finished_at"] = stamp
            save_job(job)
            append_journal({
                "type": "heavy-queue.cancelled",
                "at": stamp,
                "job_id": job_id,
                "worker_id": job.get("worker_id") or "",
                "desk": job_desk(job),
                "need": job.get("need") or "",
                "cause": cause,
                "started": bool(job.get("started_at")),
            })
            cancelled.append(job_id)
            if running:
                kills.append((job.get("runner_pid"), job.get("runner_stamp")))
                if job.get("command_pid"):
                    kills.append((job.get("command_pid"), None))
    for pid, stamp in kills:
        stop_pid(pid, stamp)
    return cancelled
