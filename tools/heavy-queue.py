#!/usr/bin/env python3
"""The heavy-job queue — a capped local queue for agent seats
(issue #1083).

WHY: seats verifying their work on a shared-CPU host collide
not on the building but on the heavy local runs — a full
suite, a release check, a fingerprint re-earn, a media
render — each seat acting as if it owned the CPU. This queue
serializes those runs: heavy jobs take a number, a cap stated
in a settings file admits at most that many at once, and a
status read names the work, so a stalled heavy job is visible
as more than slowness.

SHAPE: adopted from the GPU queue (the laptop queue standing
in daily use) — submit / wait / status, job ids of the form
YYYYMMDD-HHMMSS-slug-rand4, one JSON record per job, wait
exit codes carrying the job's own outcome. GNU parallel /
xargs -P carry a cap but not the cross-seat persistence or
the status read; those two are what this build exists for,
and they are why the form is a standalone tool rather than
a registry command: a registry handler returns a status the
command contract maps to an exit code, and neither a
detached execution that survives its admitter nor a wait
that exits with the job's own code can be expressed in that
contract.

THE QUEUE HOME is the consumer's own: --home DIR wins, else
the GAMERIGHT_HEAVY_QUEUE_HOME environment variable, else
~/.gameright/heavy-queue/. State lives in the home, never
beside the script:
  heavy-queue-settings.json   the discipline (below)
  jobs/<id>.json              one record per job (the
                              cross-seat truth)
  logs/<id>.log               the job's combined output
  journal.jsonl               landings consumed and wait
                              signals, one event a line
  hands/<worker>.json         a worker's wait signals,
                              while the seat still stands
  runner.pid                  the runner's pid + creation
                              stamp
  queue.lock                  the state lock
Every job's execution is a detached `_run-one` process that
writes its own record, so a job survives the runner; the
runner only admits, and it is on-demand — an idle queue
holds no process.

WHAT ENTERS: heavy local runs only. Every job carries its
class on the job: suite | release-check | fingerprint-run |
media. An unknown class is refused at submit, naming the
bad value. Cheap gates and the building itself never enter.

DOORS: a seat submits its heavy jobs under its door
(--door). A door is a name in design/routes.yaml. The
board's task:* labels are grouping, not doors.
Dispatch by door means a door named in that file.
Admission is strict submission order (FIFO) across
doors, under the cap — a door's jobs, submitted
together, run together in the order submitted. No
door-fairness reordering exists in this form; if one is
ever wanted it gets stated and built as exactly that.
This queue records the name it is given; it does not
read the map.

THE SETTING: the discipline is a toggleable setting in the
settings file in the home — {"enforcement": "on"|"off",
"cap": N}, in the laptop queue's settings.json shape —
read at submit time, with the setting stamped once onto
each job's record so later readers read the stamp, never
re-derive the mode from a file that moved. Defaults, when
no settings file stands: enforcement ON, cap 1. With
enforcement OFF, a submitted heavy job is still recorded
(its record stamps the mode) but runs at once, without
queuing. Status states the current setting on its face in
both positions — a toggled-off queue is visible in every
read, never a silent absence of the discipline. A settings
file that exists but cannot be read, or carries insane
values, reads UNKNOWN and refuses submits: an unreadable
stated form is never silently replaced by the defaults.
The wait bound stands in the same file
(``wait_bound_seconds``). Absent, it is the seat's whole
cycle as GR #1480 states it: 30 minutes. A present value
that is not a positive integer is UNKNOWN, with the rest
of the file.

THE CANCELLATION TIE (issue #1508): every job names the
worker it serves (``--worker``), and a suite submission
names the need its result feeds (``--need``, the PR or
the issue). The queue tracks its jobs by that worker id.
``consume`` takes one landing journal event and acts on
it — a ``pr.merged`` cancels the still-open jobs whose
need is that PR; a ``worker.finished`` cancels the open
jobs of that worker, the seat having dissolved. A job
still waiting is cancelled and never starts. A job
already running is stopped. The act reads the event it
was handed. It does not poll for one.

THE WAIT SIGNAL (issue #1508): a queued job whose wait
crosses the stated bound is signaled once, while it is
still waiting. The signal is appended to the queue
home's journal and written into the worker's hands, and
it names the worker and the desk (``--desk`` when the
submission names one, otherwise the door). The seat can
still ride the board, spill, or drop the local run.

PLATFORM SEAMS, stated: a job's command is one string
run under the platform's shell — POSIX `/bin/bash -c`;
Windows PowerShell (`powershell -NoProfile -Command`).
State mutations hold one lock — fcntl.flock on POSIX,
msvcrt.locking on Windows. A standing process is a pid
plus its creation stamp, so a recycled pid is never
mistaken for it: the stamp is read from /proc on Linux and
from the process's creation time on Windows; on a platform
offering neither read, liveness falls back to existence
alone — that platform's weaker form, named here rather
than hidden. The stamp proves identity, not life, so the
liveness read also reads the process's state — the state
letter in /proc on Linux, the exit code on Windows — and a
process read as dead (a zombie on Linux, an exited process
on Windows) is not alive whatever its stamp says. Detachment is a new session on POSIX and a
detached process group on Windows.

USAGE:
  heavy-queue.py [--home DIR] submit --by my-seat \
      --worker WORKER --door my-door --class suite \
      --need owner/repo#1234 --title "full suite" \
      -- python3 -m pytest
  heavy-queue.py [--home DIR] submit --by my-seat \
      --worker WORKER --door my-door --class media \
      --title "render batch" --command "./render.sh" --wait
  heavy-queue.py [--home DIR] consume --event landing.json
  heavy-queue.py [--home DIR] hands --worker WORKER
  heavy-queue.py [--home DIR] wait JOB_ID [--tail 60]
  heavy-queue.py [--home DIR] status [JOB_ID]
  heavy-queue.py [--home DIR] settings \
      [--enforcement on|off] [--cap N] [--wait-bound N]

EXIT CODES: submit prints the job id. wait exits 0 if the
job succeeded, the job's own exit code (or 1) if it failed
or was cancelled, 2 if the wait itself timed out or the
job is unknown. consume exits 2 when the event is not a
landing it can read.
"""

import argparse
import json
import os
import random
import re
import shlex
import string
import subprocess
import sys
import time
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


# ---------------------------------------------------------------------------
# the state lock — one lock around every state mutation, so
# concurrent seats and the runner never interleave a record
# write: fcntl.flock on POSIX, msvcrt.locking on Windows.
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# job records — one JSON file per job, written atomically.
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# the settings file — the discipline's stated form.
# ---------------------------------------------------------------------------


def read_settings():
    """(settings, source): source names where the stated form
    stands. (None, error) when a settings file exists but cannot be
    read or carries insane values — UNKNOWN, never the defaults."""
    if not SETTINGS_FILE.exists():
        return dict(DEFAULT_SETTINGS), "commissioned defaults (no settings file)"
    try:
        data = json.loads(SETTINGS_FILE.read_text())
    except (OSError, json.JSONDecodeError) as e:
        return None, f"settings file unreadable: {e}"
    if not isinstance(data, dict):
        return None, "settings file is not a JSON object"
    enf = data.get("enforcement")
    if enf not in ("on", "off"):
        return None, f"settings enforcement is {enf!r} (accepted: on, off)"
    cap = data.get("cap")
    if not isinstance(cap, int) or isinstance(cap, bool) or cap < 1:
        return None, f"settings cap is {cap!r} (accepted: a positive integer)"
    if "wait_bound_seconds" not in data:
        bound = DEFAULT_SETTINGS["wait_bound_seconds"]
    else:
        bound = data.get("wait_bound_seconds")
        if (not isinstance(bound, int) or isinstance(bound, bool)
                or bound < 1):
            return None, (
                f"settings wait_bound_seconds is {bound!r} "
                "(accepted: a positive integer)")
    return {
        "enforcement": enf,
        "cap": cap,
        "wait_bound_seconds": bound,
    }, str(SETTINGS_FILE)


def write_settings(settings):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(settings, indent=2) + "\n", newline="\n")
    os.replace(tmp, SETTINGS_FILE)


# ---------------------------------------------------------------------------
# process identity — a pid plus its creation stamp, so a
# recycled pid is never mistaken for a standing process.
# The stamp: /proc start time on Linux, the creation time
# on Windows; a platform offering neither read gets
# existence-only liveness (its weaker form, stated in
# the docstring).
#
# Identity is not life: the stamp proves the pid is the
# same process, and a dead process can keep its stamp —
# a zombie retains its /proc entry whole, stamp and all
# (issue #1410). Liveness therefore also reads the
# process's state: state Z (or X) on Linux, an exited
# process on Windows, is not alive whatever its stamp
# says.
# ---------------------------------------------------------------------------


def _stamp_supported():
    return sys.platform.startswith("linux") or os.name == "nt"


def _proc_stamp(pid):
    """The creation stamp for pid, or None when the process is
    not there (on a platform with a stamp read)."""
    if sys.platform.startswith("linux"):
        try:
            with open(f"/proc/{pid}/stat") as f:
                return int(f.read().rsplit(")", 1)[1].split()[19])
        except (OSError, IndexError, ValueError):
            return None
    if os.name == "nt":
        return _win_creation_stamp(pid)
    return None


def _proc_state(pid):
    """The process state letter from /proc (Linux), or None
    when the process is not there or this platform offers
    no state read."""
    if not sys.platform.startswith("linux"):
        return None
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError, ValueError):
        return None


def _win_creation_stamp(pid):  # pragma: no cover - Windows only
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return None
        try:
            created = wintypes.FILETIME()
            exited = wintypes.FILETIME()
            kern = wintypes.FILETIME()
            user = wintypes.FILETIME()
            ok = kernel32.GetProcessTimes(
                handle,
                ctypes.byref(created),
                ctypes.byref(exited),
                ctypes.byref(kern),
                ctypes.byref(user),
            )
            if not ok:
                return None
            return (created.dwHighDateTime << 32) | created.dwLowDateTime
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return None


def _win_exited(pid):  # pragma: no cover - Windows only
    """True when the process has exited. Windows holds no
    zombie state: an exited process's creation stamp still
    reads back while a handle to it stands open, so the
    exit code is the state read there — STILL_ACTIVE (259)
    is the only answer that means alive. An unreadable
    process answers False: absence is the stamp read's
    call, never this one's."""
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(
                    handle, ctypes.byref(code)):
                return False
            return code.value != 259
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return False


def _stands_dead(pid):
    """A positive read that the process is dead though its
    identity still reads back: state Z (or X) on Linux —
    the zombie, whose /proc entry outlives it — or an
    exited process on Windows. Anything else answers
    False; only a positive dead read condemns."""
    if sys.platform.startswith("linux"):
        return _proc_state(pid) in ("Z", "X")
    if os.name == "nt":
        return _win_exited(pid)
    return False


def pid_alive(pid, stamp=None):
    if pid is None:
        return False
    if _stamp_supported():
        current = _proc_stamp(pid)
        if current is None:
            return False
        if stamp is not None and current != stamp:
            return False
        # The stamp proves this pid is the same process;
        # it does not prove the process lives (issue #1410).
        return not _stands_dead(pid)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def runner_alive():
    try:
        lines = RUNNER_PID.read_text().split()
        pid = int(lines[0])
        stamp = int(lines[1]) if len(lines) > 1 else None
    except (OSError, ValueError, IndexError):
        return False
    return pid_alive(pid, stamp)


# ---------------------------------------------------------------------------
# detached spawning — a job's execution is its own process,
# in its own session (POSIX) or detached process group
# (Windows), so it survives the runner; the runner only
# admits. Children inherit the resolved home through the
# environment, so every process reads the same queue.
# ---------------------------------------------------------------------------


def _spawn_detached(argv, stdout=None, stderr=None):
    env = dict(os.environ)
    env[ENV_HOME] = str(HOME)
    kw = dict(
        stdout=stdout if stdout is not None else subprocess.DEVNULL,
        stderr=stderr if stderr is not None else subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        cwd=str(HOME),
        env=env,
    )
    if os.name == "nt":
        kw["creationflags"] = 0x00000200 | 0x00000008
    else:
        kw["start_new_session"] = True
    return subprocess.Popen(argv, **kw)


def ensure_runner():
    """Start the on-demand runner if none stands. The runner exits
    when the queue drains, so an idle queue holds no process."""
    with locked():
        if runner_alive():
            return
        log = open(HOME / "runner.log", "a")
        _spawn_detached(
            [sys.executable, str(Path(__file__).resolve()), "_runner"],
            stdout=log, stderr=log)
        for _ in range(50):
            if runner_alive():
                return
            time.sleep(0.1)


def spawn_run_one(job_id):
    _spawn_detached(
        [sys.executable, str(Path(__file__).resolve()), "_run-one", job_id])


def shell_argv(command):
    """A job's command under the platform's shell form:
    /bin/bash -c on POSIX, PowerShell on Windows."""
    if os.name == "nt":
        return ["powershell", "-NoProfile", "-Command", command]
    return ["/bin/bash", "-c", command]


def run_one(job_id):
    """The job's own execution: run the command, stream its output
    to the job's log, and write the outcome onto the job's record.
    Runs detached, so the job finishes even if the runner dies."""
    with locked():
        job = load_job(job_id)
        if job is None or job.get("status") != "waiting":
            return 0
        job["status"] = "running"
        job["started_at"] = now_iso()
        job["runner_pid"] = os.getpid()
        job["runner_stamp"] = _proc_stamp(os.getpid())
        save_job(job)
    log_path = LOGS / f"{job_id}.log"
    with open(log_path, "a", newline="\n") as log:
        log.write(f"--- heavy-queue job {job_id}: {job['title']} "
                  f"[{job['job_class']}] door={job.get('door')} "
                  f"started {job['started_at']}\n")
        log.flush()
        proc = subprocess.Popen(
            shell_argv(job["command"]),
            cwd=job.get("cwd") or str(HOME),
            stdout=log, stderr=subprocess.STDOUT)
        with locked():
            job = load_job(job_id)
            # The landing won between the running stamp and the
            # command: stop the command, and leave the cause.
            if job is None or job.get("status") == "cancelled":
                proc.kill()
                proc.wait()
                return 0
            job["command_pid"] = proc.pid
            save_job(job)
        code = proc.wait()
    with locked():
        job = load_job(job_id)
        # A landing that landed while the command ran has
        # already written the cancellation. The command's
        # own exit does not overwrite that cause.
        if job is None or job.get("status") == "cancelled":
            return 0
        job["status"] = "done" if code == 0 else "failed"
        job["exit_code"] = code
        job["finished_at"] = now_iso()
        save_job(job)
    return 0


def runner():
    """Admit waiting jobs in submission order while the running
    count stands under the cap (re-read from the settings file at
    each admission, so a cap change lands on the next job). Exit
    when nothing waits and nothing runs."""
    stamp = _proc_stamp(os.getpid())
    RUNNER_PID.write_text(
        f"{os.getpid()} {stamp if stamp is not None else ''}\n",
        newline="\n")
    try:
        while True:
            settings, _ = read_settings()
            cap = settings["cap"] if settings else DEFAULT_SETTINGS["cap"]
            bound = (settings["wait_bound_seconds"] if settings
                     else DEFAULT_SETTINGS["wait_bound_seconds"])
            with locked():
                jobs = all_jobs()
                running = [j for j in jobs if j.get("status") == "running"]
                # A running record whose process is gone is an
                # orphan: name it failed on the record, never let
                # it hold a cap slot silently.
                live = []
                for j in running:
                    if pid_alive(j.get("runner_pid"), j.get("runner_stamp")):
                        live.append(j)
                    else:
                        j["status"] = "failed"
                        j["exit_code"] = None
                        j["finished_at"] = now_iso()
                        j["orphan"] = True
                        save_job(j)
                waiting = [j for j in jobs if j.get("status") == "waiting"
                           and j.get("mode") == "queued"]
                waiting.sort(key=lambda j: (j["created_at"], j["id"]))
                # The wait is the queue's own clock. This is not
                # a poll for landings; consume is the only act
                # that reads one.
                now = now_iso()
                for j in waiting:
                    signal_waiting(j, bound, now)
                admitted = []
                for j in waiting[: max(0, cap - len(live))]:
                    admitted.append(j["id"])
                idle = not live and not waiting
            for job_id in admitted:
                spawn_run_one(job_id)
            if idle and not admitted:
                return 0
            time.sleep(1)
    finally:
        try:
            RUNNER_PID.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# the tie and the signal — a landing is consumed, a long
# wait is written once into the journal and the worker's
# hands. Neither act reorders the queue or moves the cap.
# ---------------------------------------------------------------------------


def _hands_name(worker_id):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(worker_id)).strip("._")
    return cleaned or "worker"


def append_journal(event):
    ensure_state()
    with open(JOURNAL, "a", newline="\n") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")


def write_hands(worker_id, signal):
    HANDS.mkdir(parents=True, exist_ok=True)
    path = HANDS / f"{_hands_name(worker_id)}.json"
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


# ---------------------------------------------------------------------------
# the acts: submit / wait / status / settings / consume / hands.
# ---------------------------------------------------------------------------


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
            log_path = LOGS / f"{job_id}.log"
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
    waiting.sort(key=lambda j: (j["created_at"], j["id"]))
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


def settings_cmd(args):
    settings, source = read_settings()
    if settings is None:
        die(f"settings UNKNOWN ({source}); refusing to write over a "
            "stated form that cannot be read")
    changed = False
    if args.enforcement is not None:
        settings["enforcement"] = args.enforcement
        changed = True
    if args.cap is not None:
        if args.cap < 1:
            die(f"cap must be a positive integer, got {args.cap}")
        settings["cap"] = args.cap
        changed = True
    if args.wait_bound is not None:
        if args.wait_bound < 1:
            die(f"wait bound must be a positive integer, "
                f"got {args.wait_bound}")
        settings["wait_bound_seconds"] = args.wait_bound
        changed = True
    if changed:
        write_settings(settings)
        source = str(SETTINGS_FILE)
    print(f"enforcement: {settings['enforcement']}")
    print(f"cap: {settings['cap']}")
    print(f"wait bound: {settings['wait_bound_seconds']}s")
    print(f"settings: {source}")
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
    path = HANDS / f"{_hands_name(worker)}.json"
    if not path.exists():
        print(f"worker {worker}: no signal")
        return 0
    print(path.read_text(encoding="utf-8"), end="")
    return 0


def main():
    ap = argparse.ArgumentParser(prog="heavy-queue.py")
    ap.add_argument(
        "--home",
        help="the queue home (default: GAMERIGHT_HEAVY_QUEUE_HOME, "
             "else ~/.gameright/heavy-queue)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("submit")
    p.add_argument("--by", required=True)
    p.add_argument("--worker", default="",
                   help="the worker id the queue tracks this job by")
    p.add_argument(
        "--door", required=True,
        help="the door the job is submitted under: a name "
             "in design/routes.yaml, not a task-group label. "
             "The queue records the name; it does not read "
             "the map")
    p.add_argument("--desk", default="",
                   help="the desk the wait signal names; the door, "
                        "when a submission does not name one")
    p.add_argument("--need", default="",
                   help="the PR or issue a suite's result feeds")
    p.add_argument("--class", dest="job_class", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--command")
    p.add_argument("--wait", action="store_true")
    p.add_argument("--wait-timeout", type=int, default=0)
    p.add_argument("--tail", type=int, default=20)
    p.add_argument("rest", nargs=argparse.REMAINDER)
    p.set_defaults(fn=submit)

    p = sub.add_parser("wait")
    p.add_argument("job_id")
    p.add_argument("--timeout", type=int, default=0)
    p.add_argument("--tail", type=int, default=20)
    p.set_defaults(fn=lambda a: wait_for(a.job_id, a.timeout, a.tail))

    p = sub.add_parser("status")
    p.add_argument("job_id", nargs="?")
    p.set_defaults(fn=status)

    p = sub.add_parser("settings")
    p.add_argument("--enforcement", choices=("on", "off"))
    p.add_argument("--cap", type=int)
    p.add_argument("--wait-bound", dest="wait_bound", type=int)
    p.set_defaults(fn=settings_cmd)

    p = sub.add_parser("consume")
    p.add_argument("--event", required=True,
                   help="one landing journal event as JSON "
                        "(a path, or - for stdin)")
    p.set_defaults(fn=consume)

    p = sub.add_parser("hands")
    p.add_argument("--worker", required=True)
    p.set_defaults(fn=hands)

    p = sub.add_parser("_runner")
    p.set_defaults(fn=lambda a: runner())

    p = sub.add_parser("_run-one")
    p.add_argument("job_id")
    p.set_defaults(fn=lambda a: run_one(a.job_id))

    args = ap.parse_args()
    configure_home(resolve_home(args.home))
    rest = getattr(args, "rest", None)
    if rest and rest[0] == "--":
        args.rest = rest[1:]
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
