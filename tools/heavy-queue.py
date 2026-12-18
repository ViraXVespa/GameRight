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
(--door). Admission is strict submission order (FIFO)
across doors, under the cap — a door's jobs, submitted
together, run together in the order submitted. No
door-fairness reordering exists in this form; if one is
ever wanted it gets denominated and built as exactly that.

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
denomination is never silently replaced by the defaults.

PLATFORM SEAMS, denominated: a job's command is one string
run under the platform's shell — POSIX `/bin/bash -c`;
Windows PowerShell (`powershell -NoProfile -Command`).
State mutations hold one lock — fcntl.flock on POSIX,
msvcrt.locking on Windows. A standing process is a pid
plus its creation stamp, so a recycled pid is never
mistaken for it: the stamp is read from /proc on Linux and
from the process's creation time on Windows; on a platform
offering neither read, liveness falls back to existence
alone — that platform's weaker form, named here rather
than hidden. Detachment is a new session on POSIX and a
detached process group on Windows.

USAGE:
  heavy-queue.py [--home DIR] submit --by my-seat \
      --door my-door --class suite --title "full suite" \
      -- python3 -m pytest
  heavy-queue.py [--home DIR] submit --by my-seat \
      --door my-door --class media --title "render batch" \
      --command "./render.sh" --wait
  heavy-queue.py [--home DIR] wait JOB_ID [--tail 60]
  heavy-queue.py [--home DIR] status [JOB_ID]
  heavy-queue.py [--home DIR] settings \
      [--enforcement on|off] [--cap N]

EXIT CODES: submit prints the job id. wait exits 0 if the
job succeeded, the job's own exit code (or 1) if it failed,
2 if the wait itself timed out or the job is unknown.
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
DEFAULT_SETTINGS = {"enforcement": "on", "cap": 1}

# The queue home and everything in it; set by configure_home
# before any act. State never lives beside the script.
HOME = None
JOBS = None
LOGS = None
SETTINGS_FILE = None
RUNNER_PID = None
LOCK_FILE = None


def configure_home(home):
    global HOME, JOBS, LOGS, SETTINGS_FILE, RUNNER_PID, LOCK_FILE
    HOME = Path(home)
    JOBS = HOME / "jobs"
    LOGS = HOME / "logs"
    SETTINGS_FILE = HOME / "heavy-queue-settings.json"
    RUNNER_PID = HOME / "runner.pid"
    LOCK_FILE = HOME / "queue.lock"


def resolve_home(explicit=None):
    """The queue home, in the denomination's order: an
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
# the settings file — the discipline's denomination.
# ---------------------------------------------------------------------------


def read_settings():
    """(settings, source): source names where the denomination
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
    return {"enforcement": enf, "cap": cap}, str(SETTINGS_FILE)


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
# existence-only liveness (its weaker form, denominated in
# the docstring).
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


def pid_alive(pid, stamp=None):
    if pid is None:
        return False
    if _stamp_supported():
        current = _proc_stamp(pid)
        if current is None:
            return False
        return stamp is None or current == stamp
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
        code = proc.wait()
    with locked():
        job = load_job(job_id)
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
# the acts: submit / wait / status / settings.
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
    job = {
        "id": new_job_id(title),
        "title": title,
        "submitted_by": args.by,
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


def age_text(iso_then, iso_now=None):
    if not iso_then:
        return "?"
    then = datetime.fromisoformat(iso_then)
    now = datetime.fromisoformat(iso_now) if iso_now \
        else datetime.now().astimezone()
    secs = max(0, int((now - then).total_seconds()))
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
              f"queuing (cap {settings['cap']} when on; settings: {source})")
    else:
        print(f"heavy queue: enforcement ON, cap {settings['cap']} "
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
        print(f"  {i}. {j['id']}  [{j['job_class']}]  {j['title']!r} "
              f"(door {j.get('door')}, by {j.get('submitted_by')}) "
              f"— waiting {age_text(j['created_at'])}")
    done = [j for j in jobs if j.get("status") in ("done", "failed")]
    done.sort(key=lambda j: j.get("finished_at") or "", reverse=True)
    for j in done[:3]:
        print(f"recent: {j['id']}  [{j['job_class']}]  {j['title']!r} — "
              f"{j['status']} (exit {j.get('exit_code')}, "
              f"finished {j.get('finished_at')})")
    return 0


def settings_cmd(args):
    settings, source = read_settings()
    if settings is None:
        die(f"settings UNKNOWN ({source}); refusing to write over a "
            "denomination that cannot be read")
    changed = False
    if args.enforcement is not None:
        settings["enforcement"] = args.enforcement
        changed = True
    if args.cap is not None:
        if args.cap < 1:
            die(f"cap must be a positive integer, got {args.cap}")
        settings["cap"] = args.cap
        changed = True
    if changed:
        write_settings(settings)
        source = str(SETTINGS_FILE)
    print(f"enforcement: {settings['enforcement']}")
    print(f"cap: {settings['cap']}")
    print(f"settings: {source}")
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
    p.add_argument("--door", required=True)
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
    p.set_defaults(fn=settings_cmd)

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
