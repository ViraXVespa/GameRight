"""The GPU queue adapter (signaling plan §3.2) — Beat 2, Tranche 2.

Watches the laptop queue as a movement source, with the two-pool
rule encoded: the GPU pool is exactly one tenant, and the standard
is *productive* work, never busyness.

Reads (via a QueueSource): the queue folders' job and result
records and the staged registry — the same records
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
    gpu.chain_stalled               a staged entry on a declared
                                    chain route stands not running
                                    past its declaration's window
                                    (edge-triggered per entry)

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

Stated forms this adapter makes where the plan leaves the shape
to the build:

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
  an explicit ``job_class`` field on the record wins; a run
  matching one of the deployment's declared verification
  markers (QueueConfig.verification_markers — a job kind and
  the arg its args open with) is verification; a job carrying
  a linked issue is productive; anything else is
  ``unclassified`` and never silently productive. Which run
  shapes a deployment counts as verification is that
  deployment's declared fact, not a convention shipped here.
  The lane axis from the queue's job-classes work
  (``class_effective``: cpu vs gpu) is a different axis and is
  deliberately not read here.
* **Started-at evidence.** A running job's own record carries no
  start stamp (the runner writes started_at only into the result
  at finish). The live source therefore reports the running job
  file's creation time on the host as the start evidence; a
  source that knows better (a fixture, a future runner stamp)
  sets ``started_at`` on the record and that wins.
* **Chain stall (issue #1326).** A staged entry whose route
  stands declared in the queue's chain-route record
  (``chain_routes`` on the snapshot — explicit data, the
  classifier law's form) and which stands not running in
  either lane past its declaration's window (``window_minutes``,
  the queue-side declaration's own stated value; 10 minutes
  on the DepthDriver evidence) fires ``gpu.chain_stalled``
  once per entry episode, keyed on the entry and its staged
  stamp. The clock is the entry's ``staged_at``; the event's
  time is the crossing (staged plus window). The
  release-condition carve-out: an entry whose release
  condition stands unmet on a *live* predecessor — the named
  entry still staged or dispatched with its job standing or
  running, the named job standing or running in either lane —
  is waiting lawfully and fires nothing; a condition whose
  predecessor is terminal, withdrawn, or nowhere is no
  shelter. The baseline primes the fired set silently, like
  every standing condition: state that already stands at the
  first whole read emits nothing. The event's sub_contact
  derives from the entry's issue repo through the
  deployment's declared mapping, as every job event's does —
  the journal's router carries it to main and the owning
  desk from there, the family's standing flow.
* **The staging owner (issue #1251).** The plan's none-staged
  critical signal names an owner for staging the next job
  (§5 #11); the event forms carry that owner as a declared
  fact, never a hardcoded name: the tenant-idle event and
  every job terminal event carry ``staging_owner`` in their
  refs — the deployment's QueueConfig.staging_owner, which
  this house derives from its standing staffing record (the
  desk holding the channel's pool). Undeclared, the refs
  carry None and the router's voices name no owner: an
  unnamed owner is honest; a baked-in one is a retired name
  standing in for a derivation.
* **The watcher's tenancy (issue #1251).** The resident
  verification watcher (DepthDriver's ``smoke --watch``)
  holds the card beside the queue, never in it — its runs
  are no queue job, so the queue-side verification
  condition could never see the tenancy it exists to name
  (it fired zero times while the watch held the card
  daily). The watcher's own record — its lock document,
  the one its status read judges, carried on the snapshot
  as the watch section — is the observable surface: a live
  holder whose activity stands running or reviewing IS a
  verification tenant, and the ordering signal fires from
  that surface in the same event form, its refs naming the
  watch as the tenant's source and its case. A waiting
  watch holds nothing; a dead holder's record is no
  tenancy (the source judges the holder live host-side —
  pid and process start — as the watch's own status read
  does). When a queue job is the verification tenant, the
  queue form stands and the watch form does not double it.
* **Clocks.** Event times are epoch seconds, per the envelope.
  The queue's records carry ISO stamps on the host's clock; a
  stamp with no offset is read as the host's zone
  (America/Chicago), never as UTC.
* **File boundaries.** This module is the differ:
  QueueAdapter and its derivation. The read model stands in
  queue_model.py and the sources in queue_source.py; both were
  split from this file at its own joints, and this module
  re-exports their names so the surface the spine and the tests
  consume is unchanged. The stated forms above stand here,
  whole, as the adapter's record.
"""

from __future__ import annotations

import time

from .envelope import Event, make_event
from .queue_model import (
    HOST_TZ, PRODUCTIVE, UNCLASSIFIED, VERIFICATION, JobRecord,
    QueueConfig, QueueReadError, QueueSnapshot, ResultRecord,
    SECTIONS, StagedEntry, classify_job, epoch_of)
from .queue_source import (
    DictQueueSource, LiveQueueSource, QueueSource, live_ps,
    snapshot_from_state, watch_ps)

INGRESS = "gpu-queue"

JOB_QUEUED = "gpu.job_queued"
JOB_STARTED = "gpu.job_started"
JOB_FINISHED = "gpu.job_finished"
JOB_FAILED = "gpu.job_failed"
JOB_REPEATING = "gpu.job_repeating"
TENANT_IDLE = "gpu.tenant_idle"
TENANT_VERIFICATION_ONLY = "gpu.tenant_verification_only"
CHAIN_STALLED = "gpu.chain_stalled"

# Which coordinator owns a repo's queue work — the envelope's
# sub_contact — is the deployment's declared mapping
# (QueueConfig.sub_contacts); no deployment's desks ship here.
# A repo absent from the map carries no sub_contact.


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

    def __init__(self, source: QueueSource, sink=None,
                 config: QueueConfig | None = None):
        self._source = source
        self._sink = sink
        self._config = config or QueueConfig()
        self._prev: QueueSnapshot | None = None
        self._announced_queued: set[str] = set()   # job/entry ids
        self._announced_started: set[str] = set()  # job ids
        self._announced_terminal: set[str] = set()  # job id + finished_at
        self._idle = False
        self._verification_only = False
        self._chain_stalled: set[str] = set()  # entry episode keys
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
            jobs=dict(snap.jobs), sections_ok=snap.sections_ok,
            pending_cpu=snap.pending_cpu, running_cpu=snap.running_cpu,
            chain_routes=snap.chain_routes, watch=snap.watch)
        for name in degraded:
            setattr(merged, name, getattr(prev, name))
            if name == "watch":
                # The watch record is a single document, not a
                # job set: the freeze carries it whole.
                continue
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
        for entry in snap.staged.values():
            # Standing state emits nothing: a chain entry already
            # past its window at the baseline is primed silently.
            if self._chain_stall(snap, entry) is not None:
                self._chain_stalled.add(self._chain_episode(entry))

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
                    refs={"queue_surface":
                          self._config.staged_surface,
                          "feeder_entry": entry.id},
                    summary=f"GPU job queued: {_short(entry.title)} "
                            f"(staged in the "
                            f"{self._config.staged_surface_prose})"))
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
                    refs={"queue_surface":
                          self._config.staged_surface,
                          "feeder_entry": entry.id, "catch_up": True},
                    summary=f"GPU job queued: {_short(entry.title)} "
                            f"(staged in the "
                            f"{self._config.staged_surface_prose}; "
                            f"first seen dispatched)"))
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
                      "staged_next": self._staged_next(snap),
                      "staging_owner":
                          self._config.staging_owner or None},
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

    def _watch_tenant(self, snap) -> JobRecord | None:
        """The resident verification watcher as the tenant, when
        its own record shows it holding the card (issue #1251):
        a live holder whose activity stands running or reviewing.
        A waiting watch holds nothing; a dead holder's record is
        no tenancy (the source judged the holder live host-side,
        pid and process start, as the watch's own status read
        does). The returned record is the watch in job shape for
        the one event form: its id names the watch and its case,
        its declared class is verification."""
        watch = snap.watch
        if not watch or not watch.get("live"):
            return None
        activity = watch.get("activity") or {}
        if activity.get("kind") not in ("running", "reviewing"):
            return None
        case = activity.get("case") or "smoke watch"
        return JobRecord(
            id=f"smoke-watch:{case}",
            title=activity.get("label") or f"smoke watch: {case}",
            submitted_by="smoke-watch", kind="watch",
            created_at=activity.get("since"),
            raw={"job_class": VERIFICATION,
                 "watch_case": case,
                 "watch_since": activity.get("since"),
                 "watch_activity": activity.get("kind")})

    def _verification_condition(self, snap):
        """(tenant job, waiting job) while the tenant runs
        verification and productive work waits, else None. The
        tenant is a queue job running verification, or — when no
        queue job is the tenant — the resident watch holding the
        card by its own record (issue #1251)."""
        tenant = next((j for j in snap.running.values()
                       if classify_job(j, self._config) == VERIFICATION),
                      None)
        if tenant is None:
            tenant = self._watch_tenant(snap)
        if tenant is None:
            return None
        waiting = [e.as_job() for e in snap.staged.values() if e.standing]
        waiting += list(snap.pending.values())
        for job in waiting:
            if classify_job(job, self._config) == PRODUCTIVE:
                return tenant, job
        return None

    @staticmethod
    def _chain_episode(entry: StagedEntry) -> str:
        return f"{entry.id}@{entry.staged_at}"

    def _condition_alive(self, snap, entry: StagedEntry) -> bool:
        """A chain entry's release condition stands unmet on a
        LIVE predecessor (the feeder's hold, read in miniature
        from the snapshot): the named entry still staged, or
        dispatched with its job standing/running in either lane
        and no terminal record; the named job standing/running
        in either lane. Terminal, withdrawn, or nowhere is dead
        — no shelter."""
        raw = entry.raw
        after_entry = raw.get("after_entry")
        if after_entry is not None:
            pred = snap.staged.get(after_entry)
            if pred is None:
                return False
            if pred.status == "staged":
                return True
            if pred.status != "dispatched":
                return False
            job_id = pred.raw.get("dispatched_job_id") or pred.job_id
            if not job_id or job_id in snap.done:
                return False
            return (job_id in snap.pending or job_id in snap.running
                    or job_id in snap.pending_cpu
                    or job_id in snap.running_cpu)
        after_job = raw.get("after_job")
        if after_job is not None:
            if after_job in snap.done:
                return False
            return (after_job in snap.pending or after_job in snap.running
                    or after_job in snap.pending_cpu
                    or after_job in snap.running_cpu)
        return False

    def _chain_stall(self, snap, entry: StagedEntry):
        """(declaration, waiting_seconds) when this entry stands
        stalled under the chain rule, else None: standing
        (staged, not dispatched), on a route the snapshot's
        record declares, past the declaration's window, and not
        sheltered by a live release condition."""
        if not entry.standing or not entry.route:
            return None
        decl = snap.chain_routes.get(entry.route)
        if decl is None:
            return None
        window = decl.get("window_minutes")
        if not isinstance(window, (int, float)) or isinstance(window, bool) \
                or window <= 0:
            return None
        staged_epoch = epoch_of(entry.staged_at, snap.taken_at)
        waiting = snap.taken_at - staged_epoch
        if waiting < window * 60:
            return None
        if self._condition_alive(snap, entry):
            return None
        return decl, waiting

    def _condition_events(self, snap) -> list[Event]:
        events = []
        idle = self._idle_condition(snap)
        if idle and not self._idle:
            owner = self._config.staging_owner or None
            events.append(make_event(
                TENANT_IDLE, occurred_at=snap.taken_at,
                observed_at=snap.taken_at, provenance="observed",
                source_key=f"gpu-queue:tenant:idle:{snap.taken_at:.3f}",
                source_record={"condition": "tenant_idle",
                               "taken_at": snap.taken_at},
                ingress=INGRESS,
                sub_contact=self._config.sub_contacts.get(
                    self._config.queue_repo, ""),
                repo=self._config.queue_repo,
                refs={"staged_next": None,
                      "staging_owner": owner},
                summary="GPU tenant idle: no job running, none "
                        "pending, none staged"
                        + (f" Staging owner: {owner}."
                           if owner else "")))
        self._idle = idle
        condition = self._verification_condition(snap)
        if condition is not None and not self._verification_only:
            tenant, waiting = condition
            refs = {"tenant_job": tenant.id,
                    "tenant_source": ("smoke-watch"
                                      if tenant.kind == "watch"
                                      else "queue"),
                    "waiting_job": waiting.id,
                    "waiting_issue": waiting.issue}
            if tenant.kind == "watch":
                refs["watch_case"] = tenant.raw.get("watch_case")
                refs["watch_since"] = tenant.raw.get("watch_since")
                summary = (f"GPU tenant busy only with verification "
                           f"(the resident smoke watch: "
                           f"{tenant.raw.get('watch_case')}) while "
                           f"productive work waits "
                           f"({waiting.issue or waiting.id})")
            else:
                summary = (f"GPU tenant busy only with verification "
                           f"({_short(tenant.title, 50)}) while "
                           f"productive work waits "
                           f"({waiting.issue or waiting.id})")
            events.append(self._event(
                TENANT_VERIFICATION_ONLY, snap, tenant,
                occurred_at=snap.taken_at,
                source_key=f"gpu-queue:tenant:verification-only:"
                           f"{tenant.id}:{waiting.id}:"
                           f"{snap.taken_at:.3f}",
                refs=refs,
                summary=summary))
        self._verification_only = condition is not None
        for entry in sorted(snap.staged.values(), key=_order_key):
            stall = self._chain_stall(snap, entry)
            if stall is None:
                continue
            episode = self._chain_episode(entry)
            if episode in self._chain_stalled:
                continue
            self._chain_stalled.add(episode)
            decl, waiting = stall
            window = decl.get("window_minutes")
            crossed = epoch_of(entry.staged_at, snap.taken_at) \
                + float(window) * 60
            events.append(self._event(
                CHAIN_STALLED, snap, entry.as_job(),
                occurred_at=crossed,
                source_key=f"gpu-queue:entry:{entry.id}:chain-stalled:"
                           f"{entry.staged_at}",
                refs={"route": entry.route,
                      "window_minutes": window,
                      "waiting_minutes": round(waiting / 60, 1),
                      "entry_class": entry.class_effective,
                      "queue_surface": self._config.staged_surface},
                summary=f"GPU chain entry stalled: "
                        f"{_short(entry.title)} has stood staged "
                        f"{round(waiting / 60)} min on declared route "
                        f"{entry.route} without running "
                        f"(window {window} min)"))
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
            "job_class": classify_job(job, self._config),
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
            sub_contact=self._config.sub_contacts.get(
                job.repo or "", ""),
            worker=job.submitted_by or "",
            repo=job.repo or "",
            refs=full_refs,
            summary=summary,
        )
