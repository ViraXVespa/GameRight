from __future__ import annotations
from typing import Protocol
from .records import CommentRecord, FlagRecord, GateRecord, IssueRecord, JobRecord, PRRecord, WorkerRecord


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


class FixtureFlags:
    def __init__(self, flags: list[FlagRecord] | None = None):
        self._flags = list(flags or [])

    def set(self, flags: list[FlagRecord]) -> None:
        self._flags = list(flags)

    def flags(self) -> list[FlagRecord]:
        return list(self._flags)
