"""The Surface Monitor (GR #1724): the Surface Adapter's
ingestion part — session-data ingestion with programmatic
observation as the default.

The design of record (GR #1721) names the app the Surface
Adapter: one process per surface, its governing logics
uniform, its per-surface difference carried by swappable
drivers that make the surface's data ingestible. This module
is the Adapter's ingestion part: it stands on an ingestion
driver's read (GR #1723's shape — ``read(cursor)`` returns
the surface's new raw records past the cursor and the cursor
advanced over exactly that ground) and derives what the
records *mean*: the movement events the journal carries.
The driver makes records ingestible, whole and keyed; what
a record means is the Monitor's, as the driver build states
the division.

The method is the Author's Question 2 answer, verbatim:
"Programmatic observation should be the default where a
system has access to its own session logs. Report based
systems should only be used when that is impossible. Self
reporting not only adds cost (worker has to spend tokens
doing the report), but it also makes reporting less reliable
(agents can skip instruction... Such as DD workers all
saying "Issue" for what they're working on)." So the Monitor
derives a worker's lifecycle from the surface's own session
records — the session's birth, the spawn record that joins
it to its parent, the completion handoff that states its
finish — and never asks the worker to say anything. The
reported path (the dispatch/finish wrapper, ``emit.py``, and
the runtime adapter's reported seam) stands as the fallback
form for a surface with no readable session store: kept,
named as fallback, and never the default where a store
stands readable. The deployment's reported-path-only
ingress declaration (design/signal.md) is that fallback's
standing shape.

What the Monitor derives, in the journal's standing
vocabulary, provenance ``observed``, ingress
``surfacemonitor``:

- ``worker.started`` / ``worker.finished`` — a spawned
  session's lifecycle, keyed exactly as the runtime
  adapter's observed derivation keys them
  (``runtime:{worker}:started:{started_at:.3f}`` and its
  finished twin), so the same movement derived by both
  paths keys identically and the journal takes it once.
  A worker's work label rides its started event, derived
  from its own task brief by the session source's stated
  form (``runtime_source.derive_label``) — the worker
  states nothing; the record does.
- ``worker.activity`` — the session reader's tool-call
  supply, adopted as product form here: one event per
  tool call a worker's own transcript records, its summary
  the readable line the call states — the tool's name and
  a screened digest of its salient argument, under the
  reader screen's discipline (a digest carrying anything
  credential-shaped yields the tool's name alone, with the
  withholding stated; never the call's raw text).
- ``worker.screen`` — the monitor datum (GR #1732): what
  a worker's thread currently shows, derived in this
  build as the series' design states it — the Surface
  Monitor's own product, observed session data made
  ingestible. One event per worker per newest own call:
  the call's own readable line (the activity supply's
  form, under the same reader screen), keyed
  ``runtime:{worker}:screen:{seq}`` — the retired relay's
  carriage keying, with the worker keyed by the session
  this Monitor itself joined. That keying is the cure
  for the carriage's broken join (GR #1712 §4): the
  relay joined the runtime activity store's ``agent_id``
  against the journal's worker ids on the premise that
  the two were one key space, and the standing workers'
  emit-named ids stood in neither — the relay read zero
  rows every cycle and the datum arrived from nothing.
  Here there is no second key space to join: the screen's
  worker is the session the Monitor joined from the
  surface's own spawn records, so the carriage holds by
  construction, and a surface whose sessions the Monitor
  can read is a surface whose workers' screens it can
  state. The datum displaces nothing — not the worker's
  authored line, not its label, not its activity: it is
  the thread's showing, stated as such, and the
  projection folds the newest per worker as it did the
  relay's.

The chat-history-to-readable piece (the Author's Question
3 answer: "It's both.") stands in this build in its first
home: the Monitor's uniform logic turning what the driver
reads into readable form — the activity supply above, the
page's readable account of what a session did. Its second
home — an internal writer standing after the Monitor,
taking what the Monitor ingests and doing the turning as
its own act — stands staged under the series' internal
writers subissue (GR #1727), and the staging's reason is
stated plainly: the writer consumes the journal's record
stream, which stands only once the Adapter and this Monitor
stand; this build carries the home that needs nothing
after it. The record stands on GR #1724's face.

Stated forms, in the standing adapters' discipline:

* **Baseline, then diff.** The first poll establishes the
  baseline silently: standing sessions build the
  scaffolding and derive nothing — history is not
  re-reported, which is what keeps a fresh Monitor from
  firing a signal for all of history. Movement is what
  changes after the baseline.
* **The catch-up chain.** A worker first seen (after
  baseline) already finished derives its missed chain in
  source order — started, then finished — from the one
  terminal record, as the runtime adapter states it.
* **Forked items are never the session's own.** A
  transcript opens with items inherited from its parent,
  re-stamped; an item is the session's own iff its
  invariant ``row_created_at`` stands at or after the
  session's birth (−2 s), the session source's stated
  grain. A forked call never stands as the session's
  activity; a forked spawn record never joins.
* **Finishes state from the parents' handoffs.** The
  runtime writes a completion handoff into the parent's
  transcript at the child's true finish; the Monitor
  extracts the header's three fields and nothing else —
  the report body is never read into a record (the
  session source's stated form, shared by import).
* **Death is not derived here.** A worker with no handoff
  reads running, however quiet: its death, when it comes,
  is the runtime adapter's heartbeat-missed derivation
  over the same records — the one derivation path for
  death (§5 #4), not a second one here.
* **The screen is standing state, derived per newest
  call.** A worker's screen fires once per newest own
  call — when the thread's showing changes, never on a
  cadence — and the baseline marks the standing showing
  derived with the rest of the standing scaffolding, so
  a fresh Monitor states no worker's current screen as
  news. A quiet worker's screen simply stands at its
  last call; a worker with no own call yet has no screen
  to state, and none is invented for it.
* **Roots derive no worker events.** A session no spawn
  record joins is a desk's own chat session: it names
  lineages and carries the joins and handoffs its
  transcript states, and its own items are not the
  Monitor's events. The Author's own ingress into those
  chats is its own subissue's route (GR #1730), not this
  derivation's side effect.

The derivation is written against the session-record
shape the Muse driver yields (``session_header`` and
``item`` records, keyed by agent and session): a surface
whose driver makes its records into that shape is
observed by this Monitor unchanged; a surface whose
records cannot take that shape brings its own derivation
beside this one, in the same form. Grok Build is the
standing second surface: its session store stands on its
own machine in the layout the Author's Question 4 answer
names (organized first by working directory, second by
session id), no Grok store stands on this machine to
observe, and its ingestion stands staged behind its
driver — observation by design, unproven live, and never
report-based by default. The evidence stands on
GR #1724's face.
"""
from __future__ import annotations
from .digests import activity_summary  # noqa: F401
from .monitor import SurfaceMonitor  # noqa: F401


__all__ = ["SurfaceMonitor", "activity_summary"]
