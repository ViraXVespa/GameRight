"""Sources of record: the interfaces the adapters and the router
read, and their implementations.

The signaling layer never keeps state of its own about the world;
it reads the systems of record through these sources — at intake
(the adapters) and again at handling time (the router's live
resolution, §3.7). Three implementations stand behind each
interface:

- **Fixture sources** — in-memory, scripted, clock-controlled. The
  scripted movement suite runs against these: a sandbox board and a
  fixture queue, as the test plan (§9) specifies.
- **Live sources** — the real reads: GitHub through the ``gh`` CLI
  (§3.1), the GPU queue through a deployment-configured command
  (its argv is the deployment's declaration, not a hard-coded host
  path), worker emissions through the file the dispatch/finish
  wrappers append to.

Records are plain dataclasses with a canonical ``record_dict`` —
the adapter hashes it into the event's ``source_hash``, tying the
event to the exact record it was derived from.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass, field
from typing import Protocol


@dataclass
class CommentRecord:
    id: str
    author: str
    body: str
    created_at: float
    updated_at: float

    def record_dict(self) -> dict:
        return asdict(self)


@dataclass
class IssueRecord:
    repo: str
    number: int
    title: str
    state: str  # open | closed
    author: str = ""
    labels: tuple[str, ...] = ()
    body: str = ""
    comments: tuple[CommentRecord, ...] = ()
    created_at: float = 0.0
    updated_at: float = 0.0
    closed_at: float | None = None
    # The milestone's title, or "" when none stands — the
    # board-state reconciler's grouping axis reads it (#1181).
    milestone: str = ""
    # The assignment field's logins (issue #1460): on an
    # assignment-form board the field carries THAT the issue
    # is held — the holder's identity stands in the journal's
    # claim events, never here.
    assignees: tuple[str, ...] = ()

    def record_dict(self) -> dict:
        data = asdict(self)
        data["labels"] = list(self.labels)
        data["assignees"] = list(self.assignees)
        return data


@dataclass
class PRRecord:
    repo: str
    number: int
    title: str
    state: str  # open | closed
    merged: bool = False
    merged_at: float | None = None
    author: str = ""
    labels: tuple[str, ...] = ()
    body: str = ""
    comments: tuple[CommentRecord, ...] = ()
    created_at: float = 0.0
    updated_at: float = 0.0
    head_sha: str = ""
    mergeable: bool | None = None
    checks: str = "none"  # success | failure | pending | none — the rollup
    closing_refs: tuple[int, ...] = ()  # issue numbers this PR closes on merge

    def record_dict(self) -> dict:
        data = asdict(self)
        data["labels"] = list(self.labels)
        data["closing_refs"] = list(self.closing_refs)
        return data


@dataclass
class JobRecord:
    id: str
    state: str  # queued | running | finished | failed
    kind: str = ""  # productive | verification | "" (unclassified)
    issue_ref: str = ""  # e.g. "DepthDriver#2340"
    submitted_at: float = 0.0
    started_at: float | None = None
    finished_at: float | None = None
    restarts: int = 0

    def record_dict(self) -> dict:
        return asdict(self)


@dataclass
class WorkerRecord:
    worker_id: str
    sub_contact: str = ""
    issue_ref: str = ""
    state: str = "running"  # running | finished
    started_at: float = 0.0
    last_heartbeat: float = 0.0
    finished_at: float | None = None
    heartbeat_interval: float = 900.0  # the declared interval (§5 #4)
    # The worker's own viewer line (#951): plain language for an
    # outside viewer, at most 15 words, authored by the worker
    # doing the work at the moment of movement and carried on
    # the emission it already sends — never written by anyone
    # else on the worker's behalf.
    line: str = ""
    # The worker's work label (#951): its own words for the work
    # in its hands, carried on its started emission.
    label: str = ""
    # The worker's GUIP phase (#1079): the step of the work
    # loop the worker states it stands in (one of the
    # envelope's PHASES), carried on its lifecycle emissions —
    # the started states the step it takes the work up in, a
    # finished the step the work ended in. Stated by the
    # worker alone; an empty phase states nothing.
    phase: str = ""
    # The worker's door (#1157, re-derived by #1229): a door
    # of the carried map — the door the work's address
    # resolves to — carried on its lifecycle emissions. The
    # wrapper resolves the dispatcher's statement against
    # the standing tree's map before the record is written;
    # an empty door states nothing.
    door: str = ""
    # The worker that spawned this one, where the record knows
    # it (#1018): the emission form's parent field, and the
    # session-file source's spawn join. The runtime adapter's
    # derivers carry it into the events' refs.
    parent: str = ""
    # The worker's read-only standing (#1453): a read/measure/
    # report-only worker, stated by the dispatching desk on
    # the started emission. The Author's policy (2026-12-10:
    # readonly workers don't count against the limits) in the
    # record's own form: the runtime adapter carries the
    # standing into the started event's refs, and the pool-
    # staffing comparison reads it there — present in the
    # fold, excluded from the counted set. Fix work from a
    # read-only worker's findings is a separate dispatch and
    # carries no such standing.
    readonly: bool = False

    def record_dict(self) -> dict:
        return asdict(self)


@dataclass
class GateRecord:
    gate_id: str
    title: str
    state: str  # held | released | parked | closed
    held_work: str = ""

    def record_dict(self) -> dict:
        return asdict(self)


class GitHubSource(Protocol):
    def issues(self, repo: str) -> list[IssueRecord]: ...
    def prs(self, repo: str) -> list[PRRecord]: ...
    def issue(self, repo: str, number: int) -> IssueRecord | None: ...
    def pr(self, repo: str, number: int) -> PRRecord | None: ...


class QueueSource(Protocol):
    def jobs(self) -> list[JobRecord]: ...


class RuntimeSource(Protocol):
    def workers(self) -> list[WorkerRecord]: ...


class GatesSource(Protocol):
    def gates(self) -> list[GateRecord]: ...


# ----------------------------------------------------------------
# Fixtures: the sandbox board, queue and runtime the suite scripts.
# ----------------------------------------------------------------


class FixtureGitHub:
    """An in-memory board. Tests script movement by mutating records
    and advancing the fixture clock; every mutation stamps
    ``updated_at`` from that clock, so occurred-at times are the
    script's."""

    def __init__(self, now: float = 0.0):
        self.now = now
        self._issues: dict[tuple[str, int], IssueRecord] = {}
        self._prs: dict[tuple[str, int], PRRecord] = {}
        self._comment_seq = 0

    def advance(self, seconds: float) -> None:
        self.now += seconds

    def add_issue(self, issue: IssueRecord) -> IssueRecord:
        issue.created_at = issue.created_at or self.now
        issue.updated_at = self.now
        self._issues[(issue.repo, issue.number)] = issue
        return issue

    def add_pr(self, pr: PRRecord) -> PRRecord:
        pr.created_at = pr.created_at or self.now
        pr.updated_at = self.now
        self._prs[(pr.repo, pr.number)] = pr
        return pr

    def add_comment(self, repo: str, number: int, author: str, body: str, *, pr: bool = False) -> CommentRecord:
        self._comment_seq += 1
        comment = CommentRecord(
            id=f"c{self._comment_seq}", author=author, body=body,
            created_at=self.now, updated_at=self.now,
        )
        record = (self._prs if pr else self._issues)[(repo, number)]
        record.comments = record.comments + (comment,)
        record.updated_at = self.now
        return comment

    def set_issue_labels(self, repo: str, number: int, labels: tuple[str, ...]) -> None:
        record = self._issues[(repo, number)]
        record.labels = labels
        record.updated_at = self.now

    def close_issue(self, repo: str, number: int) -> None:
        record = self._issues[(repo, number)]
        record.state = "closed"
        record.closed_at = self.now
        record.updated_at = self.now

    def reopen_issue(self, repo: str, number: int) -> None:
        record = self._issues[(repo, number)]
        record.state = "open"
        record.closed_at = None
        record.updated_at = self.now

    def set_pr(self, repo: str, number: int, **changes) -> PRRecord:
        record = self._prs[(repo, number)]
        for key, value in changes.items():
            setattr(record, key, value)
        record.updated_at = self.now
        return record

    def issues(self, repo: str) -> list[IssueRecord]:
        return [r for (rp, _), r in sorted(self._issues.items()) if rp == repo]

    def prs(self, repo: str) -> list[PRRecord]:
        return [r for (rp, _), r in sorted(self._prs.items()) if rp == repo]

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return self._issues.get((repo, number))

    def pr(self, repo: str, number: int) -> PRRecord | None:
        return self._prs.get((repo, number))


class FixtureQueue:
    def __init__(self):
        self._jobs: dict[str, JobRecord] = {}

    def add(self, job: JobRecord) -> JobRecord:
        self._jobs[job.id] = job
        return job

    def set(self, job_id: str, **changes) -> JobRecord:
        job = self._jobs[job_id]
        for key, value in changes.items():
            setattr(job, key, value)
        return job

    def jobs(self) -> list[JobRecord]:
        return [self._jobs[k] for k in sorted(self._jobs)]


class FixtureRuntime:
    def __init__(self):
        self._workers: dict[str, WorkerRecord] = {}

    def add(self, worker: WorkerRecord) -> WorkerRecord:
        self._workers[worker.worker_id] = worker
        return worker

    def set(self, worker_id: str, **changes) -> WorkerRecord:
        worker = self._workers[worker_id]
        for key, value in changes.items():
            setattr(worker, key, value)
        return worker

    def workers(self) -> list[WorkerRecord]:
        return [self._workers[k] for k in sorted(self._workers)]


class FixtureGates:
    def __init__(self, gates: list[GateRecord] | None = None):
        self._gates = list(gates or [])

    def set(self, gates: list[GateRecord]) -> None:
        self._gates = list(gates)

    def gates(self) -> list[GateRecord]:
        return list(self._gates)


class FileGates:
    """The live gates source: the registry file, re-read per call."""

    def __init__(self, path):
        self.path = path

    def gates(self) -> list[GateRecord]:
        from pathlib import Path

        path = Path(self.path)
        if not path.is_file():
            return []
        return parse_gates_registry(path.read_text(encoding="utf-8"))


@dataclass
class FlagRecord:
    """One flag on the studio surface: who raised it, at what, when."""

    flag_id: str
    person: str
    subject: str = ""
    raised_at: float = 0.0
    resolved: bool = False

    def record_dict(self) -> dict:
        return asdict(self)


class FixtureFlags:
    def __init__(self, flags: list[FlagRecord] | None = None):
        self._flags = list(flags or [])

    def set(self, flags: list[FlagRecord]) -> None:
        self._flags = list(flags)

    def flags(self) -> list[FlagRecord]:
        return list(self._flags)
