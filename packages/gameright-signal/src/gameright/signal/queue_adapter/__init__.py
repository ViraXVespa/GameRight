"""The GPU queue adapter (signaling plan §3.2) — Beat 2, Tranche 2.

Watches the laptop queue as a movement source, with the two-pool
rule encoded: the GPU pool is exactly one tenant, and the standard
is *productive* work, never busyness.

Reads (via a QueueSource): the queue folders' job and result
records and the staged registry — the same records
``gpu-queue.py status`` and ``gpu-queue.py staged`` read. Emits
§3.6-envelope events (envelope/ — the spine's module, Tranche 1),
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
  queue_model/ and the sources in queue_source/; both were
  split from this file at its own joints, and this module
  re-exports their names so the surface the spine and the tests
  consume is unchanged. The stated forms above stand here,
  whole, as the adapter's record.
"""
from __future__ import annotations
from ..queue_model import (
    HOST_TZ, PRODUCTIVE, UNCLASSIFIED, VERIFICATION, JobRecord,
    QueueConfig, QueueReadError, QueueSnapshot, ResultRecord,
    SECTIONS, StagedEntry, classify_job, epoch_of)
from ..queue_source import (
    DictQueueSource, LiveQueueSource, QueueSource, live_ps,
    snapshot_from_state, watch_ps)
from .adapter import QueueAdapter  # noqa: F401
from .vocabulary import (
    CHAIN_STALLED,  # noqa: F401
    INGRESS,  # noqa: F401
    JOB_FAILED,  # noqa: F401
    JOB_FINISHED,  # noqa: F401
    JOB_QUEUED,  # noqa: F401
    JOB_REPEATING,  # noqa: F401
    JOB_STARTED,  # noqa: F401
    TENANT_IDLE,  # noqa: F401
    TENANT_VERIFICATION_ONLY,  # noqa: F401
)
