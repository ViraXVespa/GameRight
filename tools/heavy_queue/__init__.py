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
from the process's creation time on Windows and macOS; on a
platform offering none of these reads, liveness falls back to existence
alone — that platform's weaker form, named here rather
than hidden. The stamp proves identity, not life, so the
liveness read also reads the process's state — the state
letter in /proc on Linux, libproc's status on macOS, the exit code on Windows — and a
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
from .cli import main  # noqa: F401
from .home import (
    CLASSES,  # noqa: F401
    CYCLE_BOUND_SECONDS,  # noqa: F401
    DEFAULT_SETTINGS,  # noqa: F401
    ENV_HOME,  # noqa: F401
    HANDS,  # noqa: F401
    HOME,  # noqa: F401
    JOBS,  # noqa: F401
    JOURNAL,  # noqa: F401
    LOCK_FILE,  # noqa: F401
    LOGS,  # noqa: F401
    RUNNER_PID,  # noqa: F401
    SETTINGS_FILE,  # noqa: F401
    all_jobs,  # noqa: F401
    configure_home,  # noqa: F401
    die,  # noqa: F401
    ensure_state,  # noqa: F401
    job_path,  # noqa: F401
    load_job,  # noqa: F401
    locked,  # noqa: F401
    new_job_id,  # noqa: F401
    now_iso,  # noqa: F401
    resolve_home,  # noqa: F401
    save_job,  # noqa: F401
    slugify,  # noqa: F401
)
from .jobs import (
    consume,  # noqa: F401
    hands,  # noqa: F401
    status,  # noqa: F401
    submit,  # noqa: F401
    wait_for,  # noqa: F401
)
from .journal import (
    age_seconds,  # noqa: F401
    age_text,  # noqa: F401
    append_journal,  # noqa: F401
    job_desk,  # noqa: F401
    signal_waiting,  # noqa: F401
    stop_pid,  # noqa: F401
    write_hands,  # noqa: F401
)
from .liveness import (
    _proc_stamp,  # noqa: F401
    _proc_state,  # noqa: F401
    pid_alive,  # noqa: F401
    runner_alive,  # noqa: F401
)
from .needs import (
    cancel_jobs,  # noqa: F401
    landing_selection,  # noqa: F401
)
from .runner import (
    ensure_runner,  # noqa: F401
    run_one,  # noqa: F401
    runner,  # noqa: F401
    shell_argv,  # noqa: F401
    spawn_run_one,  # noqa: F401
)
from .settings import (
    read_settings,  # noqa: F401
    settings_cmd,  # noqa: F401
    write_settings,  # noqa: F401
)
