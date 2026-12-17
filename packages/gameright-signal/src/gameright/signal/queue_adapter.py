"""The GPU queue adapter (signaling plan §3.2) — Beat 2, Tranche 2
(issue #952).

Watches the laptop queue as a movement source, with the two-pool
rule encoded: the GPU pool is exactly one tenant, and the standard
is *productive* work, never busyness.

Reads (via a QueueSource): the queue folders' job and result
records and the feeder's staged registry — the same records
``gpu-queue.py status`` and ``gpu-queue.py staged`` read. Emits
§3.6-envelope events (envelope.py — the spine's module, Tranche 1),
provenance ``observed``:

    gpu.job_queued                  a job or staged entry is new
    gpu.job_started                 a job appears in the running set
    gpu.job_finished                a job's result reads succeeded
    gpu.job_failed                  a job's result reads otherwise
    gpu.job_repeating               a finished job runs again
    gpu.tenant_idle                 running, pending and staged all
                                    stand empty (edge-triggered)
    gpu.tenant_verification_only    the tenant runs verification
                                    while productive work waits

Each event's ``source_key`` names the source transition it was
derived from (a job's staging, its start, its result at a stated
finished_at), so the same movement re-read keys identically and
the journal/router dedupe fires it once — the envelope's own
mechanism, used as designed. A sink with the journal's shape (any
object carrying ``append(event)``) may be attached; poll() then
appends every event it derives and still returns them.

Replaces: the queue reads inside the heartbeat and management
check. Leaves alone: the queue itself, the one-job-at-a-time rule,
and the prohibition on touching the shared checkout.

Denominations this adapter makes where the plan leaves the shape
to the build (all flagged on issue #952):

* **Baseline, then diff.** The first successful poll establishes
  the baseline and emits nothing for state that already stands —
  the journal's replay and the reconciler own cold-start truth.
  Every later poll diffs against the last *good* snapshot.
* **Catch-up chain.** A job first seen already done (it queued,
  ran and finished inside one poll gap — an adapter outage, a
  cold start over a fast job) emits its missed chain in source
  order: queued (its created_at), started (its result's
  started_at), then the terminal event. No movement is lost
  because the watcher blinked; none is doubled, because the
  chain is derived from the one terminal record.
* **An unreadable queue is UNKNOWN, never idle.** A failed
  snapshot read emits nothing, changes no state, and surfaces on
  the health line. The queue client's own status verb learned
  this (a zero-running read is confirmed by a second read before
  anything certifies from it); the adapter inherits the rule.
* **A partially unreadable queue freezes the unread section.**
  Each section of the read (pending / running / done / staged)
  carries its own integrity flag. The baseline primes only off
  one whole read — priming off a partial read would re-announce
  the missing section's standing history as new movement on the
  next poll — and mid-run, a degraded section's last good read
  is carried forward, so its contents can neither phantom-vanish
  nor flood back as catch-up when the read recovers. The health
  line names the degraded sections. (The companion defect the
  first live reads exposed — priming recorded a dispatched
  entry's job id while the announcement check keyed on the entry
  id, so standing dispatched history re-announced once after the
  baseline — is cured in _prime and covered by a regression test
  shaped like the live registry.)
* **Job class (productive vs verification)** is a purpose axis,
  derived — the queue record carries no purpose field today:
  an explicit ``job_class`` field on the record wins; a ``dd``
  job whose args open with ``smoke`` is verification (the smoke
  drain's re-earn runs are background verification by the house's
  standing account); a job carrying a linked issue is productive;
  anything else is ``unclassified`` and never silently productive.
  The lane axis from the queue's job-classes work (DD #2353,
  ``class_effective``: cpu vs gpu) is a different axis and is
  deliberately not read here.
* **Started-at evidence.** A running job's own record carries no
  start stamp (the runner writes started_at only into the result
  at finish). The live source therefore reports the running job
  file's creation time on the host as the start evidence; a
  source that knows better (a fixture, a future runner stamp)
  sets ``started_at`` on the record and that wins.
* **Clocks.** Event times are epoch seconds, per the envelope.
  The queue's records carry ISO stamps on the host's clock; a
  stamp with no offset is read as the host's zone
  (America/Chicago), never as UTC.
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

from .envelope import Event, make_event

INGRESS = "gpu-queue"

JOB_QUEUED = "gpu.job_queued"
JOB_STARTED = "gpu.job_started"
JOB_FINISHED = "gpu.job_finished"
JOB_FAILED = "gpu.job_failed"
JOB_REPEATING = "gpu.job_repeating"
TENANT_IDLE = "gpu.tenant_idle"
TENANT_VERIFICATION_ONLY = "gpu.tenant_verification_only"

PRODUCTIVE = "productive"
VERIFICATION = "verification"
UNCLASSIFIED = "unclassified"

HOST_TZ = ZoneInfo("America/Chicago")

# The desk that owns a repo's queue work, for the envelope's
# sub_contact field. Repos not listed carry no sub_contact.
SUB_CONTACTS = {"DepthDriver": "DepthDriver HQ"}


class QueueReadError(Exception):
    """A snapshot read failed; the queue's state is UNKNOWN."""


def epoch_of(value, fallback: float) -> float:
    """Epoch seconds for a queue record's timestamp.

    Accepts an epoch number, a datetime, or an ISO string; a naive
    ISO string is read on the GPU host's clock (America/Chicago).
    None — a stamp the record does not carry — falls back."""
    if value is None:
        return fallback
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, datetime):
        return value.timestamp()
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return fallback
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=HOST_TZ)
    return parsed.timestamp()


# ------------------------------------------------------------------
# The read model
# ------------------------------------------------------------------

@dataclass(frozen=True)
class JobRecord:
    """One queue job, from its job file (pending/running/done)."""

    id: str
    title: str
    submitted_by: str | None
    kind: str | None
    created_at: str | None
    priority: int | None = None
    issue: str | None = None        # e.g. "DepthDriver#2340"
    feeder_entry: str | None = None
    args: tuple = ()
    started_at: str | None = None   # start evidence, when a source has it
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict, started_at: str | None = None):
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            submitted_by=data.get("submitted_by"),
            kind=data.get("kind"),
            created_at=data.get("created_at"),
            priority=data.get("priority"),
            issue=data.get("issue"),
            feeder_entry=data.get("feeder_entry"),
            args=tuple(data.get("args") or ()),
            started_at=started_at or data.get("started_at"),
            raw=dict(data),
        )

    @property
    def repo(self) -> str | None:
        if self.issue and "#" in self.issue:
            return self.issue.split("#", 1)[0]
        return None


@dataclass(frozen=True)
class ResultRecord:
    """One job's result record (the runner's terminal stamp)."""

    job_id: str
    status: str
    exit_code: int | None = None
    reason: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            job_id=str(data.get("id", "")),
            status=str(data.get("status", "")),
            exit_code=data.get("exit_code"),
            reason=data.get("reason"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
            raw=dict(data),
        )

    @property
    def succeeded(self) -> bool:
        return self.status == "succeeded"


@dataclass(frozen=True)
class StagedEntry:
    """One feeder registry entry (gpu-queue.py staged)."""

    id: str
    title: str
    staged_at: str | None
    priority: int | None = None
    status: str = "staged"          # staged | dispatched | withdrawn
    issue: str | None = None
    job_id: str | None = None       # set when dispatched
    submitted_by: str | None = None
    kind: str | None = None
    args: tuple = ()
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            staged_at=data.get("staged_at"),
            priority=data.get("priority"),
            status=str(data.get("status", "staged")),
            issue=data.get("issue"),
            job_id=data.get("job_id"),
            submitted_by=data.get("submitted_by"),
            kind=data.get("kind"),
            args=tuple(data.get("args") or ()),
            raw=dict(data),
        )

    @property
    def standing(self) -> bool:
        """Staged and not yet dispatched/withdrawn: queued work."""
        return self.status == "staged"

    def as_job(self) -> JobRecord:
        """The entry in job shape, for class derivation."""
        return JobRecord(
            id=self.id, title=self.title,
            submitted_by=self.submitted_by, kind=self.kind,
            created_at=self.staged_at, priority=self.priority,
            issue=self.issue, args=self.args, raw=self.raw)


SECTIONS = ("pending", "running", "done", "staged")


@dataclass
class QueueSnapshot:
    """The queue's state at one read, in the adapter's read model."""

    taken_at: float                                # our clock (epoch)
    pending: dict = field(default_factory=dict)   # job id -> JobRecord
    running: dict = field(default_factory=dict)   # job id -> JobRecord
    done: dict = field(default_factory=dict)      # job id -> ResultRecord
    staged: dict = field(default_factory=dict)    # entry id -> StagedEntry
    jobs: dict = field(default_factory=dict)      # job id -> JobRecord (any set)
    # Per-section read integrity: False names a section this read
    # could not read whole (never silently an empty section).
    sections_ok: dict = field(
        default_factory=lambda: {name: True for name in SECTIONS})


def classify_job(job: JobRecord) -> str:
    """A job's purpose class: productive / verification / unclassified.

    The derivation denominated in this module's docstring: an
    explicit ``job_class`` field wins; a ``dd`` smoke run is
    verification; an issue-linked job is productive; anything else
    is unclassified, never silently productive.
    """
    declared = job.raw.get("job_class")
    if declared in (PRODUCTIVE, VERIFICATION):
        return declared
    if job.kind == "dd" and job.args and job.args[0] == "smoke":
        return VERIFICATION
    if job.issue:
        return PRODUCTIVE
    return UNCLASSIFIED


# ------------------------------------------------------------------
# Sources
# ------------------------------------------------------------------

class QueueSource:
    """A snapshot provider. snapshot() raises QueueReadError on a
    failed read; it never returns a partial snapshot as if whole."""

    def snapshot(self) -> QueueSnapshot:
        raise NotImplementedError


class DictQueueSource(QueueSource):
    """A source over plain dicts — the fixture queue of the scripted
    movement suite (§9), and this package's tests. Feed it successive
    states with set_state(); each snapshot() reads the current one.
    State shape: {"pending": [job...], "running": [job...],
    "done": [{"job": job, "result": result}...], "staged": [entry...]}.
    A state of None reads as a failure.
    """

    def __init__(self, state: dict | None = None, clock=None):
        self._state = state
        self._sections_ok = None
        self._clock = clock or time.time

    def set_state(self, state: dict | None, sections_ok: dict = None):
        self._state = state
        self._sections_ok = sections_ok

    def snapshot(self) -> QueueSnapshot:
        if self._state is None:
            raise QueueReadError("fixture source set to a failed read")
        state = self._state
        if self._sections_ok is not None:
            state = dict(state)
            state["sections"] = self._sections_ok
        return snapshot_from_state(state, self._clock())


def snapshot_from_state(state: dict, now) -> QueueSnapshot:
    """Build a snapshot from the plain-dict state shape (the shape
    DictQueueSource takes and LiveQueueSource's blob is normalised
    into, so the live reader's parsing is testable without SSH)."""
    snap = QueueSnapshot(taken_at=epoch_of(now, time.time()))
    for data in state.get("pending", []):
        job = JobRecord.from_dict(data)
        snap.pending[job.id] = job
        snap.jobs[job.id] = job
    for data in state.get("running", []):
        job = JobRecord.from_dict(data)
        snap.running[job.id] = job
        snap.jobs[job.id] = job
    for pair in state.get("done", []):
        result = ResultRecord.from_dict(pair.get("result") or {})
        snap.done[result.job_id] = result
        job_data = pair.get("job")
        if job_data:
            job = JobRecord.from_dict(job_data)
            snap.jobs.setdefault(job.id, job)
    for data in state.get("staged", []):
        entry = StagedEntry.from_dict(data)
        snap.staged[entry.id] = entry
    raw_sections = state.get("sections") or {}
    snap.sections_ok = {name: bool(raw_sections.get(name, True))
                        for name in SECTIONS}
    return snap


# The live read: one SSH call to the GPU host, mirroring the queue
# client's own routes — the queue folders' JSON records and the
# feeder registry — emitted as one JSON document. Read-only; the
# adapter never writes to the host.
_LIVE_PS = r"""
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Stop'
$q = 'C:\Users\Vira\Muse\queue'
$sections = @{ pending = $true; running = $true; done = $true; staged = $true }
function Read-Json($path) {
  try { Get-Content -Raw -LiteralPath $path | ConvertFrom-Json }
  catch { $null }
}
function Job-Files($folder, $pattern) {
  $out = @()
  $dir = Join-Path $q $folder
  if (Test-Path $dir) {
    foreach ($f in Get-ChildItem -LiteralPath $dir -Filter $pattern) {
      $j = Read-Json $f.FullName
      if ($j) { $out += ,@{ job = $j; file_created = $f.CreationTime.ToString('o') } }
    }
  }
  $out
}
$pending = @()
try { $pending = @(Job-Files 'pending' '*.json') }
catch { $sections.pending = $false }
$running = @()
try { $running = @(Job-Files 'running' '*.json') }
catch { $sections.running = $false }
$done = @()
try {
  $doneDir = Join-Path $q 'done'
  if (Test-Path $doneDir) {
    foreach ($f in Get-ChildItem -LiteralPath $doneDir -Filter '*.result.json') {
      $r = Read-Json $f.FullName
      if ($r) {
        $jobFile = Join-Path $doneDir ($r.id + '.job.json')
        $j = $null
        if (Test-Path $jobFile) { $j = Read-Json $jobFile }
        $done += ,@{ job = $j; result = $r }
      }
    }
  }
} catch { $sections.done = $false }
$staged = @()
try {
  $reg = Join-Path $q 'feeder\staged.json'
  if (Test-Path $reg) {
    $regData = Read-Json $reg
    if ($null -eq $regData) { throw 'feeder registry unreadable' }
    if ($regData.entries) { $staged = @($regData.entries) }
  }
} catch { $sections.staged = $false }
@{
  pending = $pending
  running = $running
  done = $done
  staged = $staged
  sections = $sections
} | ConvertTo-Json -Depth 8 -Compress
"""


class LiveQueueSource(QueueSource):
    """Reads the real queue on the GPU host over SSH (the same
    route and config the queue client itself uses)."""

    def __init__(self, ssh_config: str = "/home/hatch/.ssh/config",
                 host: str = "vira-laptop", clock=None, runner=None):
        self._ssh_config = ssh_config
        self._host = host
        self._clock = clock or time.time
        self._runner = runner or subprocess.run

    def snapshot(self) -> QueueSnapshot:
        # One command string, as the queue client's own ssh route
        # passes it; the script rides as an EncodedCommand so no
        # quoting between here and PowerShell can mangle it.
        import base64
        encoded = base64.b64encode(
            _LIVE_PS.encode("utf-16le")).decode("ascii")
        cmd = ["ssh", "-F", self._ssh_config, self._host,
               f"powershell -NoProfile -EncodedCommand {encoded}"]
        try:
            proc = self._runner(cmd, capture_output=True, text=True,
                                timeout=120)
        except (OSError, subprocess.SubprocessError) as exc:
            raise QueueReadError(f"ssh to {self._host} failed: {exc}")
        if proc.returncode != 0:
            raise QueueReadError(
                f"queue read on {self._host} exited {proc.returncode}: "
                f"{(proc.stderr or '').strip()[:200]}")
        text = (proc.stdout or "").lstrip("﻿")
        start = text.find("{")
        if start < 0:
            raise QueueReadError("queue read carried no JSON document")
        try:
            blob = json.loads(text[start:])
        except json.JSONDecodeError as exc:
            raise QueueReadError(f"queue read was not JSON: {exc}")
        state = {"pending": [], "running": [], "done": [],
                 "staged": blob.get("staged") or [],
                 "sections": blob.get("sections") or {}}
        for item in blob.get("pending") or []:
            state["pending"].append(item["job"])
        for item in blob.get("running") or []:
            job = dict(item["job"])
            # The running job file's creation time on the host is
            # the start evidence (see the module docstring).
            job.setdefault("started_at", item.get("file_created"))
            state["running"].append(job)
        for pair in blob.get("done") or []:
            state["done"].append({"job": pair.get("job"),
                                  "result": pair.get("result") or {}})
        return snapshot_from_state(state, self._clock())


# ------------------------------------------------------------------
# The adapter
# ------------------------------------------------------------------

def _order_key(entry: StagedEntry):
    """The feeder's staged order: priority descending, then FIFO."""
    return (-(entry.priority or 0), entry.staged_at or "", entry.id)


def _short(title: str, limit: int = 90) -> str:
    title = " ".join(str(title).split())
    return title if len(title) <= limit else title[: limit - 1] + "…"


def _job_evidence(job: JobRecord) -> dict:
    """The source record an event about this job rests on."""
    return {"job": {k: job.raw.get(k) for k in
                    ("id", "title", "kind", "issue",
                     "created_at", "feeder_entry")}}


class QueueAdapter:
    """Diffs successive queue snapshots into envelope events.

    poll() returns the events one read derives, appending each to
    the sink first when one is attached (any object with the
    journal's ``append(event)`` shape). State is held only as the
    last good snapshot plus the edge conditions — the adapter
    keeps no current-state database of its own beyond what the
    next diff needs, and the journal is the durable record.
    """

    def __init__(self, source: QueueSource, sink=None):
        self._source = source
        self._sink = sink
        self._prev: QueueSnapshot | None = None
        self._announced_queued: set[str] = set()   # job/entry ids
        self._announced_started: set[str] = set()  # job ids
        self._announced_terminal: set[str] = set()  # job id + finished_at
        self._idle = False
        self._verification_only = False
        self.last_error: str | None = None
        self.last_error_at: float | None = None
        self.last_good_at: float | None = None
        self._degraded: list[str] = []

    # -- health ----------------------------------------------------

    def health(self) -> dict:
        return {
            "last_poll_ok": self.last_error is None,
            "last_error": self.last_error,
            "last_error_at": self.last_error_at,
            "last_good_at": self.last_good_at,
            "degraded_sections": list(self._degraded),
        }

    # -- the poll ---------------------------------------------------

    def poll(self) -> list[Event]:
        try:
            snap = self._source.snapshot()
        except QueueReadError as exc:
            # UNKNOWN, never idle: no events, no state change.
            self.last_error = str(exc)
            self.last_error_at = time.time()
            return []
        self.last_error = None
        self.last_good_at = snap.taken_at
        degraded = [name for name in SECTIONS
                    if not snap.sections_ok.get(name, True)]
        self._degraded = degraded
        if self._prev is None:
            if degraded:
                # The baseline waits for one whole read: priming
                # off a partial read would re-announce the missing
                # section's history as new movement next poll.
                return []
            self._prime(snap)
            self._prev = snap
            return []
        if degraded:
            snap = self._freeze_degraded(self._prev, snap, degraded)
        prev, self._prev = self._prev, snap
        started_before = set(self._announced_started)
        events: list[Event] = []
        events += self._queued_events(prev, snap)
        events += self._started_events(prev, snap)
        events += self._terminal_events(prev, snap)
        events += self._repeating_events(prev, snap, started_before)
        events += self._condition_events(snap)
        if self._sink is not None:
            for event in events:
                self._sink.append(event)
        return events

    @staticmethod
    def _freeze_degraded(prev: QueueSnapshot, snap: QueueSnapshot,
                         degraded: list[str]) -> QueueSnapshot:
        """Carry the last good read of each degraded section
        forward: a section that failed to read is frozen, never
        emptied, so nothing in it can phantom-vanish or flood back
        as catch-up movement when the read recovers."""
        merged = QueueSnapshot(
            taken_at=snap.taken_at,
            pending=snap.pending, running=snap.running,
            done=snap.done, staged=snap.staged,
            jobs=dict(snap.jobs), sections_ok=snap.sections_ok)
        for name in degraded:
            setattr(merged, name, getattr(prev, name))
            for job_id in getattr(prev, name):
                if job_id in prev.jobs:
                    merged.jobs.setdefault(job_id, prev.jobs[job_id])
        return merged

    def _prime(self, snap: QueueSnapshot):
        """The baseline poll: record what already stands so its
        later transitions diff correctly, emitting nothing."""
        for entry in snap.staged.values():
            if entry.standing or entry.status == "dispatched":
                self._announced_queued.add(entry.id)
            if entry.job_id:
                self._announced_queued.add(entry.job_id)
        for job_id in snap.pending:
            self._announced_queued.add(job_id)
        for job_id in snap.running:
            self._announced_queued.add(job_id)
            self._announced_started.add(job_id)
        for job_id, result in snap.done.items():
            self._announced_queued.add(job_id)
            self._announced_started.add(job_id)
            self._announced_terminal.add(job_id + "@" + str(result.finished_at))
        self._idle = self._idle_condition(snap)
        self._verification_only = self._verification_condition(snap) is not None

    # -- derivation -------------------------------------------------

    def _queued_events(self, prev, snap) -> list[Event]:
        events = []
        for entry in sorted(snap.staged.values(), key=_order_key):
            if entry.standing and entry.id not in self._announced_queued:
                self._announced_queued.add(entry.id)
                events.append(self._event(
                    JOB_QUEUED, snap, entry.as_job(),
                    occurred_at=epoch_of(entry.staged_at, snap.taken_at),
                    source_key=f"gpu-queue:entry:{entry.id}:staged",
                    refs={"queue_surface": "feeder",
                          "feeder_entry": entry.id},
                    summary=f"GPU job queued: {_short(entry.title)} "
                            f"(staged in the feeder)"))
            elif (entry.status == "dispatched"
                    and entry.id not in self._announced_queued):
                # Staged and dispatched inside one poll gap: the
                # queueing still happened, and is announced once,
                # here, so its job file is never re-announced.
                self._announced_queued.add(entry.id)
                if entry.job_id:
                    self._announced_queued.add(entry.job_id)
                events.append(self._event(
                    JOB_QUEUED, snap, entry.as_job(),
                    occurred_at=epoch_of(entry.staged_at, snap.taken_at),
                    source_key=f"gpu-queue:entry:{entry.id}:staged",
                    refs={"queue_surface": "feeder",
                          "feeder_entry": entry.id, "catch_up": True},
                    summary=f"GPU job queued: {_short(entry.title)} "
                            f"(staged in the feeder; first seen "
                            f"dispatched)"))
        for job in snap.pending.values():
            if job.id in self._announced_queued:
                continue
            if job.feeder_entry and job.feeder_entry in self._announced_queued:
                # The feeder entry's queued event already carried
                # this movement; the job file is its dispatch.
                self._announced_queued.add(job.id)
                continue
            self._announced_queued.add(job.id)
            events.append(self._event(
                JOB_QUEUED, snap, job,
                occurred_at=epoch_of(job.created_at, snap.taken_at),
                source_key=f"gpu-queue:job:{job.id}:queued",
                refs={"queue_surface": "direct"},
                summary=f"GPU job queued: {_short(job.title)} "
                        f"(submitted directly)"))
        return events

    def _started_events(self, prev, snap) -> list[Event]:
        events = []
        for job in snap.running.values():
            if job.id not in self._announced_started:
                self._announced_started.add(job.id)
                if job.id not in self._announced_queued:
                    # First seen already running: complete the
                    # chain so the queueing is on the record too.
                    self._announced_queued.add(job.id)
                    events.append(self._event(
                        JOB_QUEUED, snap, job,
                        occurred_at=epoch_of(job.created_at
                                             or job.started_at,
                                             snap.taken_at),
                        source_key=f"gpu-queue:job:{job.id}:queued",
                        refs={"queue_surface": "running",
                              "catch_up": True},
                        summary=f"GPU job queued: {_short(job.title)} "
                                f"(first seen running; chain completed)"))
                events.append(self._event(
                    JOB_STARTED, snap, job,
                    occurred_at=epoch_of(job.started_at, snap.taken_at),
                    source_key=f"gpu-queue:job:{job.id}:started",
                    refs={},
                    summary=f"GPU job started: {_short(job.title)}"))
        return events

    def _terminal_events(self, prev, snap) -> list[Event]:
        events = []
        for job_id, result in snap.done.items():
            stamp = job_id + "@" + str(result.finished_at)
            if stamp in self._announced_terminal:
                continue
            self._announced_terminal.add(stamp)
            job = snap.jobs.get(job_id) or JobRecord(
                id=job_id, title=result.raw.get("title", job_id),
                submitted_by=result.raw.get("submitted_by"),
                kind=result.raw.get("kind"), created_at=None,
                raw=result.raw)
            # The catch-up chain: a job first seen already done
            # emits the movement the polls missed, in source order.
            if job_id not in self._announced_queued:
                self._announced_queued.add(job_id)
                events.append(self._event(
                    JOB_QUEUED, snap, job,
                    occurred_at=epoch_of(job.created_at
                                         or result.started_at,
                                         snap.taken_at),
                    source_key=f"gpu-queue:job:{job_id}:queued",
                    refs={"queue_surface": "done", "catch_up": True},
                    summary=f"GPU job queued: {_short(job.title)} "
                            f"(first seen done; chain completed)"))
            if job_id not in self._announced_started:
                self._announced_started.add(job_id)
                events.append(self._event(
                    JOB_STARTED, snap, job,
                    occurred_at=epoch_of(result.started_at,
                                         snap.taken_at),
                    source_key=f"gpu-queue:job:{job_id}:started",
                    refs={"catch_up": True},
                    summary=f"GPU job started: {_short(job.title)} "
                            f"(first seen done; chain completed)"))
            kind = JOB_FINISHED if result.succeeded else JOB_FAILED
            events.append(self._event(
                kind, snap, job,
                occurred_at=epoch_of(result.finished_at, snap.taken_at),
                source_key=f"gpu-queue:job:{job_id}:result:"
                           f"{result.finished_at}",
                refs={"result_status": result.status,
                      "exit_code": result.exit_code,
                      "reason": result.reason,
                      "staged_next": self._staged_next(snap)},
                evidence={"job": _job_evidence(job)["job"],
                          "result": {k: result.raw.get(k) for k in
                                     ("id", "status", "exit_code",
                                      "reason", "started_at",
                                      "finished_at")}},
                summary=(f"GPU job {'finished' if result.succeeded else 'failed'}: "
                         f"{_short(job.title)}"
                         + ("" if result.succeeded
                            else f" ({result.status}"
                                 + (f": {result.reason}" if result.reason else "")
                                 + ")"))))
        return events

    def _repeating_events(self, prev, snap, started_before) -> list[Event]:
        """A job id running again after a terminal record is the
        restart-loop pattern (the 2026-12-09 wedge): named once per
        recurrence, not once per poll.

        The rule is deliberately strict, so the runner's own move
        window (result written, job file not yet out of running)
        cannot false-fire it: the job must stand in this snapshot's
        running set, have been absent from the previous snapshot's
        running set, carry a terminal record, and have been
        announced started before this poll — a job that finished
        and restarted entirely inside one poll gap is caught at
        its next recurrence instead, and a loop by definition
        recurs."""
        events = []
        for job in snap.running.values():
            prior = snap.done.get(job.id)
            if (prior is not None
                    and job.id not in prev.running
                    and job.id in started_before):
                stamp = job.id + "@repeat@" + str(prior.finished_at)
                if stamp not in self._announced_terminal:
                    self._announced_terminal.add(stamp)
                    events.append(self._event(
                        JOB_REPEATING, snap, job,
                        occurred_at=epoch_of(job.started_at,
                                             snap.taken_at),
                        source_key=f"gpu-queue:job:{job.id}:repeating:"
                                   f"{prior.finished_at}",
                        refs={"prior_result_status": prior.status,
                              "prior_finished_at": prior.finished_at},
                        summary=f"GPU job repeating: {_short(job.title)} "
                                f"is running again after a "
                                f"{prior.status} finish"))
        return events

    # -- standing conditions (edge-triggered) ------------------------

    @staticmethod
    def _idle_condition(snap) -> bool:
        return (not snap.running and not snap.pending
                and not any(e.standing for e in snap.staged.values()))

    def _verification_condition(self, snap):
        """(tenant job, waiting job) while the tenant runs
        verification and productive work waits, else None."""
        tenant = next((j for j in snap.running.values()
                       if classify_job(j) == VERIFICATION), None)
        if tenant is None:
            return None
        waiting = [e.as_job() for e in snap.staged.values() if e.standing]
        waiting += list(snap.pending.values())
        for job in waiting:
            if classify_job(job) == PRODUCTIVE:
                return tenant, job
        return None

    def _condition_events(self, snap) -> list[Event]:
        events = []
        idle = self._idle_condition(snap)
        if idle and not self._idle:
            events.append(make_event(
                TENANT_IDLE, occurred_at=snap.taken_at,
                observed_at=snap.taken_at, provenance="observed",
                source_key=f"gpu-queue:tenant:idle:{snap.taken_at:.3f}",
                source_record={"condition": "tenant_idle",
                               "taken_at": snap.taken_at},
                ingress=INGRESS,
                sub_contact=SUB_CONTACTS["DepthDriver"],
                repo="DepthDriver",
                refs={"staged_next": None},
                summary="GPU tenant idle: no job running, none "
                        "pending, none staged"))
        self._idle = idle
        condition = self._verification_condition(snap)
        if condition is not None and not self._verification_only:
            tenant, waiting = condition
            events.append(self._event(
                TENANT_VERIFICATION_ONLY, snap, tenant,
                occurred_at=snap.taken_at,
                source_key=f"gpu-queue:tenant:verification-only:"
                           f"{tenant.id}:{waiting.id}:"
                           f"{snap.taken_at:.3f}",
                refs={"tenant_job": tenant.id,
                      "waiting_job": waiting.id,
                      "waiting_issue": waiting.issue},
                summary=f"GPU tenant busy only with verification "
                        f"({_short(tenant.title, 50)}) while "
                        f"productive work waits ({waiting.issue or waiting.id})"))
        self._verification_only = condition is not None
        return events

    # -- helpers ------------------------------------------------------

    def _staged_next(self, snap) -> str | None:
        """What the staging actuator would submit next: the head
        standing staged entry, else the head pending job."""
        standing = [e for e in snap.staged.values() if e.standing]
        if standing:
            return sorted(standing, key=_order_key)[0].id
        if snap.pending:
            return sorted(snap.pending.values(),
                          key=lambda j: (-(j.priority or 0),
                                         j.created_at or "", j.id))[0].id
        return None

    def _event(self, type_, snap, job: JobRecord, *, occurred_at,
               source_key: str, refs: dict, summary: str,
               evidence: dict | None = None) -> Event:
        full_refs = {
            "job_id": job.id,
            "job_title": job.title,
            "issue": job.issue,
            "feeder_entry": job.feeder_entry,
            "job_class": classify_job(job),
            "priority": job.priority,
        }
        full_refs.update(refs)
        return make_event(
            type_,
            occurred_at=occurred_at,
            observed_at=snap.taken_at,
            provenance="observed",
            source_key=source_key,
            source_record=evidence or _job_evidence(job),
            ingress=INGRESS,
            sub_contact=SUB_CONTACTS.get(job.repo or "", ""),
            worker=job.submitted_by or "",
            repo=job.repo or "",
            refs=full_refs,
            summary=summary,
        )
