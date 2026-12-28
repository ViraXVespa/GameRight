import json
import os
import random
import re
import string
import sys
from datetime import datetime
from pathlib import Path


if os.name == "nt":
    import msvcrt
else:
    import fcntl


ENV_HOME = "GAMERIGHT_HEAVY_QUEUE_HOME"


CLASSES = ("suite", "release-check", "fingerprint-run", "media")


# The seat's whole cycle, as GR #1480's acceptance states
# it: 30 minutes. A wait that crosses it has outlasted the
# cycle the house stated, which is when the signal fires.
CYCLE_BOUND_SECONDS = 1800


DEFAULT_SETTINGS = {
    "enforcement": "on",
    "cap": 1,
    "wait_bound_seconds": CYCLE_BOUND_SECONDS,
}


# The queue home and everything in it; set by configure_home
# before any act. State never lives beside the script.
HOME = None


JOBS = None


LOGS = None


JOURNAL = None


HANDS = None


SETTINGS_FILE = None


RUNNER_PID = None


LOCK_FILE = None


def configure_home(home):
    global HOME, JOBS, LOGS, JOURNAL, HANDS
    global SETTINGS_FILE, RUNNER_PID, LOCK_FILE
    HOME = Path(home)
    JOBS = HOME / "jobs"
    LOGS = HOME / "logs"
    JOURNAL = HOME / "journal.jsonl"
    HANDS = HOME / "hands"
    SETTINGS_FILE = HOME / "heavy-queue-settings.json"
    RUNNER_PID = HOME / "runner.pid"
    LOCK_FILE = HOME / "queue.lock"


def resolve_home(explicit=None):
    """The queue home, in the stated form's order: an
    explicit --home, the environment, the consumer's own
    default under their home directory."""
    if explicit:
        return Path(explicit).expanduser()
    env = os.environ.get(ENV_HOME)
    if env:
        return Path(env).expanduser()
    return Path.home() / ".gameright" / "heavy-queue"


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def queue_order(job):
    """Submission order: jobs stamped in the same second keep
    the sequence they were saved in (issue #2378)."""
    return (job["created_at"], job.get("seq", 0), job["id"])


def die(msg):
    print(f"heavy-queue: {msg}", file=sys.stderr)
    sys.exit(2)


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:40] or "job"


def new_job_id(title):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=4))
    return f"{stamp}-{slugify(title)}-{rand}"


def ensure_state():
    JOBS.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)


def _lock(f):
    if os.name == "nt":
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
    else:
        fcntl.flock(f, fcntl.LOCK_EX)


def _unlock(f):
    if os.name == "nt":
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        fcntl.flock(f, fcntl.LOCK_UN)


class locked:
    def __enter__(self):
        ensure_state()
        self.f = open(LOCK_FILE, "a+")
        _lock(self.f)
        return self

    def __exit__(self, *exc):
        _unlock(self.f)
        self.f.close()


def job_path(job_id):
    return JOBS / f"{job_id}.json"


def load_job(job_id):
    try:
        with open(job_path(job_id)) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def save_job(job):
    tmp = job_path(job["id"]).with_suffix(".json.tmp")
    with open(tmp, "w", newline="\n") as f:
        json.dump(job, f, indent=2)
    os.replace(tmp, job_path(job["id"]))


def all_jobs():
    ensure_state()
    out = []
    for p in sorted(JOBS.glob("*.json")):
        try:
            with open(p) as f:
                out.append(json.load(f))
        except (OSError, json.JSONDecodeError):
            continue
    return out
