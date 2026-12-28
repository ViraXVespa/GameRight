import json
import os
import shlex
import sys
import time
from pathlib import Path
from . import home
from .home import CLASSES, all_jobs, die, load_job, locked, new_job_id, now_iso, queue_order, save_job
from .journal import _hands_name, age_text
from .needs import cancel_jobs, landing_selection
from .runner import ensure_runner, spawn_run_one
from .settings import read_settings


def submit(args):
    title = (args.title or "").strip()
    if not title:
        die("title is blank: --title names the job")
    if args.job_class not in CLASSES:
        die(f"unknown class {args.job_class!r} "
            f"(accepted: {', '.join(CLASSES)})")
    command = args.command
    if args.rest:
        joined = shlex.join(args.rest)
        command = f"{command} {joined}" if command else joined
    if not command:
        die("nothing to run: pass --command or a command after --")
    settings, source = read_settings()
    if settings is None:
        die(f"settings UNKNOWN ({source}); refusing to submit")
    worker = (args.worker or "").strip()
    if not worker:
        die("the queue tracks its jobs by worker id: --worker names it")
    need = (args.need or "").strip()
    if args.job_class == "suite" and not need:
        die("a suite submission names its need: --need is the PR "
            "or issue the result feeds")
    desk = (args.desk or "").strip()
    job = {
        "id": new_job_id(title),
        "title": title,
        "submitted_by": args.by,
        "worker_id": worker,
        "door": args.door,
        "job_class": args.job_class,
        "command": command,
        "cwd": os.getcwd(),
        "created_at": now_iso(),
        "status": "waiting",
        # The setting, stamped once at submit: later readers read
        # the stamp, never re-derive the mode from a settings
        # file that moved.
        "enforcement_at_submit": settings["enforcement"],
        "cap_at_submit": settings["cap"],
        "settings_source": source,
        "mode": "queued" if settings["enforcement"] == "on" else "unqueued",
    }
    if need:
        job["need"] = need
    if desk:
        job["desk"] = desk
    with locked():
        job["created_at"] = now_iso()
        job["seq"] = max((j.get("seq", 0) for j in all_jobs()), default=0) + 1
        save_job(job)
    print(job["id"])
    if settings["enforcement"] == "off":
        # No queuing: the job runs at once, still recorded, still
        # waited on by `wait` exactly like a queued job.
        spawn_run_one(job["id"])
    else:
        ensure_runner()
    if args.wait:
        return wait_for(job["id"], args.wait_timeout, args.tail)
    return 0


def wait_for(job_id, timeout_s, tail):
    deadline = time.time() + timeout_s if timeout_s else None
    last_status = None
    while deadline is None or time.time() < deadline:
        job = load_job(job_id)
        if job is None:
            print(f"job {job_id}: unknown", file=sys.stderr)
            return 2
        if job["status"] == "cancelled":
            print(f"job {job_id}: cancelled ({job.get('cancel_cause')})")
            return 1
        if job["status"] in ("done", "failed"):
            print(f"job {job_id}: {job['status']} "
                  f"(exit code {job.get('exit_code')}, "
                  f"{job.get('started_at')} -> {job.get('finished_at')})")
            log_path = home.LOGS / f"{job_id}.log"
            if log_path.exists():
                lines = log_path.read_text(errors="replace").splitlines()
                if lines:
                    print(f"--- log tail ({tail}) ---")
                    print("\n".join(lines[-tail:]))
            if job["status"] == "done":
                return 0
            code = job.get("exit_code")
            return code if isinstance(code, int) and code != 0 else 1
        if job["status"] != last_status:
            print(f"job {job_id}: {job['status']} ...")
            last_status = job["status"]
        time.sleep(2)
    print(f"job {job_id}: still not done after {timeout_s}s",
          file=sys.stderr)
    return 2


def status(args):
    settings, source = read_settings()
    if args.job_id:
        job = load_job(args.job_id)
        if job is None:
            print(f"{args.job_id}: unknown")
            return 0
        print(json.dumps(job, indent=2))
        return 0
    if settings is None:
        print(f"heavy queue: settings UNKNOWN ({source})")
    elif settings["enforcement"] == "off":
        print(f"heavy queue: enforcement OFF — heavy jobs run WITHOUT "
              f"queuing (cap {settings['cap']} when on; "
              f"wait bound {settings['wait_bound_seconds']}s; "
              f"settings: {source})")
    else:
        print(f"heavy queue: enforcement ON, cap {settings['cap']}, "
              f"wait bound {settings['wait_bound_seconds']}s "
              f"(settings: {source})")
    jobs = all_jobs()
    running = [j for j in jobs if j.get("status") == "running"]
    running.sort(key=lambda j: (j.get("started_at") or "", j["id"]))
    for j in running:
        mode = "" if j.get("mode") == "queued" else " [unqueued]"
        print(f"running: {j['id']}  [{j['job_class']}]{mode}  "
              f"{j['title']!r} (door {j.get('door')}, by "
              f"{j.get('submitted_by')}) — age "
              f"{age_text(j.get('started_at'))}")
    if not running:
        print("running: none")
    waiting = [j for j in jobs if j.get("status") == "waiting"]
    waiting.sort(key=queue_order)
    print(f"waiting ({len(waiting)}):")
    for i, j in enumerate(waiting, 1):
        waited = f"— waiting {age_text(j['created_at'])}"
        if j.get("wait_signaled_at"):
            waited += " — signaled"
        print(f"  {i}. {j['id']}  [{j['job_class']}]  {j['title']!r} "
              f"(door {j.get('door')}, by {j.get('submitted_by')}, "
              f"worker {j.get('worker_id') or 'unnamed'}) "
              f"{waited}")
    done = [j for j in jobs
            if j.get("status") in ("done", "failed", "cancelled")]
    done.sort(key=lambda j: j.get("finished_at") or "", reverse=True)
    for j in done[:3]:
        extra = ""
        if j.get("status") == "cancelled" and j.get("cancel_cause"):
            extra = f", {j['cancel_cause']}"
        print(f"recent: {j['id']}  [{j['job_class']}]  {j['title']!r} — "
              f"{j['status']} (exit {j.get('exit_code')}{extra}, "
              f"finished {j.get('finished_at')})")
    return 0


def consume(args):
    if args.event == "-":
        raw = sys.stdin.read()
    else:
        try:
            raw = Path(args.event).read_text(encoding="utf-8")
        except OSError as exc:
            die(f"landing event cannot be read: {exc}")
    try:
        event = json.loads(raw)
    except json.JSONDecodeError as exc:
        die(f"landing event is not JSON: {exc}")
    chosen = landing_selection(event)
    if chosen is None:
        die("landing event is not a pr.merged or a worker.finished "
            "the tie can consume")
    cancelled = cancel_jobs(chosen)
    if cancelled:
        print("cancelled: " + " ".join(cancelled))
    else:
        print("cancelled: none")
    return 0


def hands(args):
    worker = (args.worker or "").strip()
    if not worker:
        die("hands names a worker: --worker is the tracking key")
    path = home.HANDS / f"{_hands_name(worker)}.json"
    if not path.exists():
        print(f"worker {worker}: no signal")
        return 0
    print(path.read_text(encoding="utf-8"), end="")
    return 0
