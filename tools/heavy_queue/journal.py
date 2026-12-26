import json
import os
import re
import subprocess
from datetime import datetime
from . import home
from .home import ensure_state, save_job
from .liveness import pid_alive


def _hands_name(worker_id):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(worker_id)).strip("._")
    return cleaned or "worker"


def append_journal(event):
    ensure_state()
    with open(home.JOURNAL, "a", newline="\n") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")


def write_hands(worker_id, signal):
    home.HANDS.mkdir(parents=True, exist_ok=True)
    path = home.HANDS / f"{_hands_name(worker_id)}.json"
    current = {"worker_id": worker_id, "signals": []}
    if path.exists():
        try:
            current = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            current = {"worker_id": worker_id, "signals": []}
    signals = [row for row in current.get("signals") or []
               if row.get("job_id") != signal["job_id"]]
    signals.append(signal)
    payload = {"worker_id": worker_id, "signals": signals}
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", newline="\n")
    os.replace(tmp, path)


def job_desk(job):
    return job.get("desk") or job.get("door") or ""


def signal_waiting(job, bound, now):
    """One signal when a still-waiting job crosses the bound.
    Caller holds the state lock."""
    if job.get("wait_signaled_at") or not job.get("worker_id"):
        return
    waited = age_seconds(job.get("created_at"), now)
    if waited < bound:
        return
    signal = {
        "type": "heavy-queue.wait",
        "at": now,
        "worker_id": job["worker_id"],
        "desk": job_desk(job),
        "door": job.get("door") or "",
        "job_id": job["id"],
        "need": job.get("need") or "",
        "seat": job.get("submitted_by") or "",
        "waited_seconds": waited,
        "bound_seconds": bound,
    }
    job["wait_signaled_at"] = now
    save_job(job)
    append_journal(signal)
    write_hands(job["worker_id"], signal)


def stop_pid(pid, stamp=None):
    """Stop a running job's process. A pid whose creation
    stamp does not match is left alone — it is not the job."""
    if not pid_alive(pid, stamp):
        return False
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True)
        return True
    import signal
    try:
        os.killpg(int(pid), signal.SIGTERM)
    except OSError:
        try:
            os.kill(int(pid), signal.SIGTERM)
        except OSError:
            return False
    return True


def age_seconds(iso_then, iso_now=None):
    if not iso_then:
        return 0
    then = datetime.fromisoformat(iso_then)
    now = datetime.fromisoformat(iso_now) if iso_now \
        else datetime.now().astimezone()
    if then.tzinfo is None and now.tzinfo is not None:
        then = then.replace(tzinfo=now.tzinfo)
    if now.tzinfo is None and then.tzinfo is not None:
        now = now.replace(tzinfo=then.tzinfo)
    return max(0, int((now - then).total_seconds()))


def age_text(iso_then, iso_now=None):
    if not iso_then:
        return "?"
    secs = age_seconds(iso_then, iso_now)
    if secs < 60:
        return f"{secs}s"
    if secs < 3600:
        return f"{secs // 60}m{secs % 60:02d}s"
    return f"{secs // 3600}h{(secs % 3600) // 60:02d}m"
