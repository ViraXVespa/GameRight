"""Sources of record: the interfaces the adapters and the router
read, and the implementations behind them.

The signaling layer never keeps state of its own about the world;
it reads the systems of record through these sources — at intake
(the adapters) and again at handling time (the router's live
resolution, §3.7). Three implementations stand behind each
interface:

- **Fixture sources** — in-memory, scripted, clock-controlled. The
  scripted movement suite runs against these: a sandbox board and a
  fixture queue, exactly as the test plan (§9) specifies.
- **Live sources** — the real reads: GitHub through the ``gh`` CLI
  (§3.1), the GPU queue through a deployment-configured command
  (the queue CLI's own argv is the deployment's declaration, so the
  adapter executes configured argv rather than hard-coding a host
  path), worker emissions through the file the dispatch/finish
  wrappers append to.

Records are plain dataclasses with a canonical ``record_dict`` —
the adapter hashes it into the event's ``source_hash``, so an event
can always be tied back to the exact record it was derived from.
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

    def record_dict(self) -> dict:
        data = asdict(self)
        data["labels"] = list(self.labels)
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
    script's, not the wall clock's."""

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


_GATE_STATE_WORDS = {
    "WAITING": "held",
    "PARKED": "parked",
    "RELEASED": "released",
    "CLOSED": "closed",
    "REMOVED": "closed",
}


def parse_gates_registry(text: str) -> list[GateRecord]:
    """The house gates registry's form: ``## G-N · title`` sections
    whose ``State:`` line opens with the vocabulary word."""
    gates: list[GateRecord] = []
    current: GateRecord | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            head = line[3:].strip()
            gate_id = head.split("·")[0].strip().split()[0] if head else ""
            if gate_id.startswith("G-"):
                current = GateRecord(gate_id=gate_id, title=head, state="held")
                gates.append(current)
            else:
                current = None
            continue
        if current is not None and "**State:**" in line:
            tail = line.split("**State:**", 1)[1].strip()
            word = tail.split()[0].strip("—- ").upper() if tail else ""
            current.state = _GATE_STATE_WORDS.get(word, current.state)
        if current is not None and "**Held work:**" in line:
            current.held_work = line.split("**Held work:**", 1)[1].strip()
    return gates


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


# ----------------------------------------------------------------
# Live GitHub source: reads through the gh CLI (§3.1).
# ----------------------------------------------------------------


def _gh_json(args: list[str]) -> list | dict:
    proc = subprocess.run(
        ["gh", "api", "--paginate", *args],
        capture_output=True, text=True, check=True,
    )
    text = proc.stdout.strip()
    if not text:
        return []
    # --paginate concatenates page bodies; each page is one JSON value.
    decoder = json.JSONDecoder()
    values: list = []
    idx = 0
    while idx < len(text):
        while idx < len(text) and text[idx] not in "[{":
            idx += 1
        if idx >= len(text):
            break
        value, end = decoder.raw_decode(text, idx)
        values.append(value)
        idx = end
    if len(values) == 1:
        return values[0]
    merged: list = []
    for value in values:
        merged.extend(value if isinstance(value, list) else [value])
    return merged


def _ts(value: str | None) -> float:
    if not value:
        return 0.0
    from datetime import datetime

    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


class GhGitHubSource:
    """Board reads through ``gh api``: issues, PRs, and their
    comments, for the repos the deployment declares. Used by the
    reconciler, the census, and live resolution — never as a
    maintained copy; every call reads the board as it stands."""

    def __init__(self, repos: list[str]):
        self.repos = repos
        self._cache: dict[str, tuple[list[IssueRecord], list[PRRecord]]] = {}

    def _load(self, repo: str) -> tuple[list[IssueRecord], list[PRRecord]]:
        if repo in self._cache:
            return self._cache[repo]
        raw_issues = _gh_json([f"repos/{repo}/issues?state=all&per_page=100"])
        comments_by_issue: dict[int, list[CommentRecord]] = {}
        for raw in _gh_json([f"repos/{repo}/issues/comments?per_page=100&sort=created&direction=asc"]):
            number = int(str(raw.get("issue_url", "")).rstrip("/").split("/")[-1] or 0)
            comments_by_issue.setdefault(number, []).append(
                CommentRecord(
                    id=str(raw["id"]), author=(raw.get("user") or {}).get("login", ""),
                    body=raw.get("body") or "",
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                )
            )
        issues: list[IssueRecord] = []
        pr_numbers: set[int] = set()
        for raw in raw_issues:
            if "pull_request" in raw:
                pr_numbers.add(int(raw["number"]))
                continue
            issues.append(
                IssueRecord(
                    repo=repo, number=int(raw["number"]), title=raw.get("title", ""),
                    state=raw.get("state", "open"), author=(raw.get("user") or {}).get("login", ""),
                    labels=tuple(lbl["name"] for lbl in raw.get("labels", [])),
                    body=raw.get("body") or "",
                    comments=tuple(comments_by_issue.get(int(raw["number"]), [])),
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                    closed_at=_ts(raw.get("closed_at")) if raw.get("closed_at") else None,
                )
            )
        prs: list[PRRecord] = []
        for raw in _gh_json([f"repos/{repo}/pulls?state=all&per_page=100"]):
            prs.append(
                PRRecord(
                    repo=repo, number=int(raw["number"]), title=raw.get("title", ""),
                    state=raw.get("state", "open"), merged=bool(raw.get("merged_at")),
                    merged_at=_ts(raw.get("merged_at")) if raw.get("merged_at") else None,
                    author=(raw.get("user") or {}).get("login", ""),
                    labels=tuple(lbl["name"] for lbl in raw.get("labels", [])),
                    body=raw.get("body") or "",
                    comments=tuple(comments_by_issue.get(int(raw["number"]), [])),
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                    head_sha=(raw.get("head") or {}).get("sha", ""),
                )
            )
        self._cache[repo] = (issues, prs)
        return self._cache[repo]

    def issues(self, repo: str) -> list[IssueRecord]:
        return list(self._load(repo)[0])

    def prs(self, repo: str) -> list[PRRecord]:
        return list(self._load(repo)[1])

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return next((i for i in self._load(repo)[0] if i.number == number), None)

    def pr(self, repo: str, number: int) -> PRRecord | None:
        return next((p for p in self._load(repo)[1] if p.number == number), None)


class CommandQueueSource:
    """The live queue source: runs the deployment's configured queue
    command and reads its JSON status. The argv is configuration —
    this module hard-codes no host, no path, no checkout (§3.2
    leaves the queue itself alone)."""

    def __init__(self, argv: list[str]):
        self.argv = argv

    def jobs(self) -> list[JobRecord]:
        proc = subprocess.run(self.argv, capture_output=True, text=True, check=True)
        payload = json.loads(proc.stdout)
        jobs = []
        for raw in payload.get("jobs", []):
            jobs.append(
                JobRecord(
                    id=str(raw["id"]), state=raw.get("state", ""),
                    kind=raw.get("kind", ""), issue_ref=raw.get("issue_ref", ""),
                    submitted_at=float(raw.get("submitted_at", 0.0)),
                    started_at=raw.get("started_at"), finished_at=raw.get("finished_at"),
                    restarts=int(raw.get("restarts", 0)),
                )
            )
        return jobs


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
