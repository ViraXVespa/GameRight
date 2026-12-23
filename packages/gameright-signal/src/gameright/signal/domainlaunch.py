"""The launcher (GR #1822): the house's own calls to
workers, wrapped so a worker's unexpected death is a
write, not a discovery.

The card's split, standing as this module's boundary:
house-owned processes — the consumers, the queue jobs,
the runners, the emit-driven seats — are called by the
house, so the house's launcher holds them. The
runtime's own seat-spawning, which the house cannot
wrap from inside, is covered in the bounded form: the
runtime intake (``domainruntime``, GR #1882) lands a
runtime seat's terminal write from the runtime's own
records — the parent's handoff for its finish, its
transcript's silence for its death, in this module's
own write form (``worker_exit``) — and the record-side
read of a worker row standing open with no sign of
life (the read layer's aged standing, stated on the
row and in the conditions — ``domainread``) stands
behind it as the noticing, the guard for whatever the
records themselves cannot state.

The launcher holds the worker's identity — its name,
and the card and door the call is for, where they are
named — and runs one process in the foreground:

- Before the call, the worker's row stands opened in
  the write side's started form, where no open row
  stands under the name; a row already standing open is
  adopted as the identity it was handed, not re-opened.
  The started form opens the worker's Job where the
  call names a tracked issue, as every start does.
- A clean finish — the process exits with code 0 —
  writes **finished** through the write side
  (:meth:`DomainWriter.worker_exit`): the standing, the
  Job's close, and the claims' clear in one act.
- Any other exit writes **died unexpectedly**, with
  the exit state, into the worker row in the same act:
  a non-zero code stated as the code, a death by
  signal stated as the signal, a process that could
  not be started stated as that. The write fires the
  NOTIFY in the act, as every write in this layer
  does — the desk learns of the death from the
  record's own signal, in the act, and the revival the
  rule calls for is attempted into the stopped seat's
  own conversation while the seat still stands.

The launcher's own verdict is its result, never an
exception for the death it recorded: a death is the
record, not the launcher's failure. The wrapped
process's console is its own — the launcher neither
captures nor pipes it; the house's runners log as they
already log.
"""

from __future__ import annotations

import signal
import subprocess
import time
from dataclasses import dataclass, field

from .domainwrite import DomainWriter


@dataclass
class LaunchResult:
    """One call's record: the worker it was for, how the
    process ended (the exit state in the row's own
    words, and whether the ending stands as a death),
    the process's return code where a process stood to
    return one, and the write side's writes for the
    call's two acts."""

    worker: str
    died: bool
    exit_state: str
    returncode: int | None
    writes: list = field(default_factory=list)


def exit_state_for(returncode: int) -> str:
    """A finished process's exit, in the row's plain
    words: the code it exited with, or the signal that
    killed it, named where the platform names it."""
    if returncode >= 0:
        return f"exit code {returncode}"
    signum = -returncode
    try:
        return f"signal {signum} ({signal.Signals(signum).name})"
    except ValueError:
        return f"signal {signum}"


class DomainLauncher:
    """The launcher over one Postgres connection: the
    write side's writer is its pen, and one call at a
    time stands on it, as the writer's own discipline
    runs. The connection is the caller's; this module
    stands no store of its own over it."""

    def __init__(self, db):
        self.db = db
        self.writer = DomainWriter(db)

    def _standing_open(self, worker: str) -> bool:
        row = self.db.execute(
            "SELECT standing FROM workers WHERE name = %s"
            " ORDER BY id LIMIT 1",
            (worker,),
        ).fetchone()
        # The read closes its own transaction here: no
        # transaction stands open across the call — the
        # wrapped process may run for hours, and the
        # connection idles clean behind it.
        self.db.rollback()
        return row is not None and row[0] == "open"

    def run(self, worker: str, argv, *, repo: str = "",
            issue_ref: str = "", desk: str = "", door: str = "",
            env=None, cwd=None) -> LaunchResult:
        """Call one worker process and write its ending.

        ``worker`` is the identity the launcher holds —
        the name its row stands under. ``argv`` is the
        call itself, in subprocess's list form. The
        started form's facts ride where they are named:
        ``repo`` and ``issue_ref`` name the call's card
        (the Job the start opens), ``desk`` is the
        publication's own desk stamp the parentage
        derivation reads, ``door`` the door the Job
        records. The process runs in the foreground with
        its console its own; its ending is written
        before this returns, on either path."""
        worker = str(worker or "")
        if not worker:
            raise ValueError("a launch names its worker — "
                             "the identity is the launcher's "
                             "whole holding")
        argv = [str(part) for part in argv]
        if not argv:
            raise ValueError("a launch names its call — an "
                             "empty argv calls nothing")
        writes: list[str] = []
        if not self._standing_open(worker):
            writes.extend(self.writer.worker_event({
                "type": "worker.started",
                "worker": worker,
                "occurred_at": time.time(),
                "repo": repo,
                "sub_contact": desk,
                "door": door,
                "refs": {"issue_ref": issue_ref} if issue_ref else {},
            }))
        try:
            proc = subprocess.run(argv, env=env, cwd=cwd, check=False)
            returncode = proc.returncode
            died = returncode != 0
            state = ("exit code 0" if returncode == 0
                     else exit_state_for(returncode))
        except OSError as exc:
            returncode = None
            died = True
            state = f"the process could not be started: {exc}"
        writes.extend(self.writer.worker_exit(
            worker, died=died,
            exit_state=state if died else "",
            at=time.time()))
        return LaunchResult(
            worker=worker, died=died, exit_state=state,
            returncode=returncode, writes=writes)


__all__ = ["DomainLauncher", "LaunchResult", "exit_state_for"]
