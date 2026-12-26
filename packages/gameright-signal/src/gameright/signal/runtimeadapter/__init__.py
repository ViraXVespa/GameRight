"""The worker runtime adapter (signaling plan §3.3) — the
adapter of record for the runtime, landed under issue #1018
from PR #967's preserved branch, where it stood as the
superset of the spine's interim deriver. The interim retires
onto this module at this landing, as the GitHub interim
retired onto ``githubadapter`` at #957's.

Carries the lifecycle of Muse workers: spawned, heartbeat,
finished, died. Two intake paths, deliberately redundant (§2):

- **Reported.** Desks and main emit through a thin dispatch/
  finish wrapper — the same act that spawns or closes out a
  worker writes the event. The derivers below
  (``report_started`` / ``report_finished``) are that seam; the
  emission-log intake is its file form, reading the append file
  ``sources/`` states ("worker emissions through the
  file the dispatch/finish wrappers append to"). The shipped
  producer of that file is ``gameright signal emit``.
- **Observed.** A poll over the runtime's own list (a
  ``RuntimeSource``) cross-checks what the reported path missed:
  a worker that appears without a wrapper's word, a finish whose
  wrapper never fired, a heartbeat that stopped, a worker that
  vanished from the list entirely.

Emits §3.6-envelope events (envelope/), ingress ``runtime``:

    worker.started            reported + observed
    worker.finished           reported (proof ref carried) +
                              observed (the flip in the list)
    worker.heartbeat_missed   observed only — the router turns it
                              into the worker.died signal (§5 #4)
    worker.flag_stopped       reported only (issue #1693) — the
                              surface that sees the flag reports
                              the stop in the act
    worker.flag_cleared       reported only (issue #1693) — the
                              clearance that closes the stop

Each event's ``source_key`` is a function of the source record and
the transition only — never of the intake path — so the same
movement derived by both paths keys identically and fires once:

    runtime:{worker_id}:started:{started_at:.3f}
    runtime:{worker_id}:finished:{finished_at:.3f}
    runtime:{worker_id}:heartbeat_missed:{last_heartbeat:.3f}
    runtime:{worker_id}:flag_stopped:{stopped_at:.3f}
    runtime:{worker_id}:flag_cleared:{cleared_at:.3f}

Within one adapter process, a movement derived by either path is
not re-derived by the other (the derived keys are the adapter's
scaffolding); across processes, the journal's idempotent append
on the dedupe key is the backstop. A sink with the journal's shape
(any object carrying ``append(event)``) may be attached; poll()
then appends every event it derives and still returns them.

The record's own fields ride the events whole: the worker's
viewer line and work label (#951) on the derivers that carry
them, and the record's ``parent`` in every lifecycle event's
refs — the parent field on the runtime emission form the
tree's stated form on #951 assigns to issue #1018's cure, so
the delegation tree reads from the journal at its true depth.
A record's read-only standing (#1453) rides its started
event's refs the same way, stated only where the record
states it: the pool-staffing comparison reads the class
from the fold, never from a second record.

Replaces: main's memory of who is running what. Leaves alone:
how desks brief and steer their workers.

Stated forms this adapter makes where the plan leaves the shape
to the build (flagged on issue #966, carried whole at #1018):

* **Baseline, then diff.** The first poll on each path establishes
  its baseline silently: the emission watermark starts at the
  file's standing end, the list scaffolding at the standing
  records. History is not re-reported; the journal's replay and
  the reconciler own cold-start truth.
* **The catch-up chain.** A worker first seen (after baseline)
  already finished emits its missed chain in source order —
  started, then finished — derived from the one terminal record.
* **The vanished worker.** A worker that disappears from the list
  while running is not forgotten: its last-seen record is retained
  as scaffolding, and when its declared interval passes with no
  finish and no heartbeat, the one heartbeat-missed derivation
  fires from the retained record, with ``refs["absent"]`` true.
  One derivation path for death (§5 #4's definition: a spawn
  record with no finish and no heartbeat past the declared
  interval), two triggers — present-but-stale, absent.
* **A finish's identity is its finished_at.** A finished line in
  the emission log whose record carries no ``finished_at`` is
  malformed for identity purposes and counts as an intake error,
  never an event with an invented stamp. On the observed path, a
  finished record without ``finished_at`` derives once, stamped
  at the first seeing poll, and the scaffolding prevents any
  re-derivation.
* **Heartbeats are not journal events.** The lifecycle's heartbeat
  is carried by the source record's ``last_heartbeat`` and by the
  missed derivation when it stops. The emission log's acts are
  the four wrapper acts; a well-formed line of any other act is
  ignored by stated form (``intake_ignored``), a malformed line
  is an error (``intake_errors``) — both counts stand on the
  adapter, neither is ever an event.
* **A flag act's identity is its moment (#1693).** A flag record
  carrying no moment (the wrapper record's ``at``, the flat
  record's ``emitted_at``) is malformed for identity purposes,
  on the finish's own terms: no stamp is invented for it. A
  flag record missing its form's fields — the stop's species,
  act or tree, the clearance's form — is refused the same way:
  at the conversion point in plain words, at the adapter's own
  intake as an intake error. A flag act never derives silently
  or half-formed; a stop the chain cannot state is announced
  where it died, never skipped.
* **Poll order.** One poll's events return in source order:
  sorted by ``occurred_at``, started before finished before
  heartbeat_missed at equal stamps.
* **The intake's one conversion point (#1577).** The
  emissions file carries two standing record shapes: the
  shipped wrapper's nested record (``act`` over the worker's
  own record dict — this module's file intake's shape) and
  the flat record a deployment's local emit form writes
  (``kind`` over top-level fields). ``derive_emission``
  below is the single conversion point where both shapes
  derive: a deployment's poller carrying the file into the
  journal derives through it, the way a directed record
  derives through the shipped direction builder — one
  construction, shared by every door that carries the file.
  A record in neither shape is refused in plain words
  (``EmissionRefused``): the deriver raises, never swallows,
  and the refusal is the carrying door's to announce — a
  record that dies at an intake announces itself there,
  never a silent skip the cursor passes over. The
  conversion is this boundary's alone; GR #1565's boundary
  registry absorbs it as a registered case when that
  re-derivation lands.
"""
from __future__ import annotations
from .adapter import RuntimeAdapter  # noqa: F401
from .derive import derive_emission  # noqa: F401
from .flags import EmissionRefused  # noqa: F401
from .records import CommandRuntimeSource  # noqa: F401
