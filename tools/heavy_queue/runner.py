import os
import subprocess
import sys
import time
from pathlib import Path
from . import home
from .home import DEFAULT_SETTINGS, ENV_HOME, all_jobs, load_job, locked, now_iso, save_job
from .liveness import _proc_stamp, pid_alive, runner_alive
from .settings import read_settings
from .journal import signal_waiting


def _spawn_detached(argv, stdout=None, stderr=None):
    env = dict(os.environ)
    env[ENV_HOME] = str(home.HOME)
    kw = dict(
        stdout=stdout if stdout is not None else subprocess.DEVNULL,
        stderr=stderr if stderr is not None else subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        cwd=str(home.HOME),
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
        log = open(home.HOME / "runner.log", "a")
        _spawn_detached(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "heavy-queue.py"), "_runner"],
            stdout=log, stderr=log)
        for _ in range(50):
            if runner_alive():
                return
            time.sleep(0.1)


def spawn_run_one(job_id):
    _spawn_detached(
        [sys.executable, str(Path(__file__).resolve().parents[1] / "heavy-queue.py"), "_run-one", job_id])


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
    log_path = home.LOGS / f"{job_id}.log"
    with open(log_path, "a", newline="\n") as log:
        log.write(f"--- heavy-queue job {job_id}: {job['title']} "
                  f"[{job['job_class']}] door={job.get('door')} "
                  f"started {job['started_at']}\n")
        log.flush()
        proc = subprocess.Popen(
            shell_argv(job["command"]),
            cwd=job.get("cwd") or str(home.HOME),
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
    home.RUNNER_PID.write_text(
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
            home.RUNNER_PID.unlink()
        except OSError:
            pass
