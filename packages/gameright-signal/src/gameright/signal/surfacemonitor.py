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
ingress declaration (docs/signal.md) is that fallback's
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

import datetime
import json
import unicodedata

from .envelope import make_event
from .runtime_source import (
    OWN_EPSILON,
    derive_label,
    presence_key,
)
# The session source's stated forms, shared by import so
# the Monitor's read of a transcript is the source's read:
# the spawn join's brief extraction, the handoff header's
# three fields, and reader-screen-v1's trip.
from .runtime_source import (
    _KEY_PREFIX,
    _LONG_RUN,
    _SECRET_VALUE,
    _brief_text_of,
    _parse_handoff,
)
from .sources import WorkerRecord

_TYPE_ORDER = {"worker.started": 0, "worker.finished": 1,
               "worker.activity": 2, "worker.screen": 3}

#: The digest's cap, the reader screen's own: a digest over
#: it yields the tool's name alone.
_DIGEST_CAP = 120

#: The arguments a call's digest reads, in the order it
#: tries them: the first that carries text states the call.
_DIGEST_KEYS = ("command", "path", "file", "query", "pattern",
                "url", "text", "message", "prompt")


def _epoch_of(ts) -> float | None:
    if not ts:
        return None
    try:
        return datetime.datetime.fromisoformat(str(ts)).timestamp()
    except (TypeError, ValueError):
        return None


def _screen_digest(text: str) -> str:
    """A call argument's first substantive line, screened:
    control and format characters stripped, whitespace
    collapsed, and \"\" where the screen trips or the cap
    falls — the withholding is the summary's to state, at
    the derivation, never a hole in the text."""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        screened = "".join(
            ch for ch in line
            if unicodedata.category(ch) not in ("Cf", "Cc"))
        screened = " ".join(screened.split())
        if not screened:
            continue
        if (_SECRET_VALUE.search(screened) or _LONG_RUN.search(screened)
                or _KEY_PREFIX.search(screened)):
            return ""
        if len(screened) > _DIGEST_CAP:
            return ""
        return screened
    return ""


def _call_digest(item: dict) -> str:
    """The salient argument of a function call, as text:
    the call's arguments (a JSON string or an object) read
    for the first of the digest keys that carries text —
    for a spawn, its brief's text item over its message,
    by the session source's stated extraction."""
    args = item.get("arguments")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {}
    if not isinstance(args, dict):
        return ""
    if item.get("name") == "subagent.spawn":
        return _brief_text_of(item)
    for key in _DIGEST_KEYS:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return value
    items = args.get("items")
    if isinstance(items, list):
        for entry in items:
            if isinstance(entry, dict) and isinstance(entry.get("text"), str) \
                    and entry["text"].strip():
                return entry["text"]
    return ""


def activity_summary(item: dict) -> str | None:
    """The readable line one function call states, or None
    where the item carries no call name: the tool's name,
    and its screened digest where one stands — a digest
    the screen withholds leaves the tool's name with the
    withholding stated; a call carrying no digestible
    argument states its name alone."""
    name = item.get("name")
    if not isinstance(name, str) or not name:
        return None
    raw = _call_digest(item)
    if not raw:
        return name
    digest = _screen_digest(raw)
    if not digest:
        return f"{name} — detail withheld by the reader screen"
    return f"{name}: {digest}"


class _Session:
    """One transcript's accumulated read in the Monitor's
    scaffolding: its birth, its join, its label, its last
    own item, the finish its parent's handoff states, and
    the activity its own calls state. Raw arguments never
    persist here — a pending spawn keeps only its brief's
    text, and only until its output joins."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.created_at: float | None = None
        self.parent = ""
        self.label = ""
        self.last_item_at = 0.0
        self.finish: dict | None = None  # {status, completed_at}
        self.pending_spawns: dict[str, str] = {}  # call_id -> brief
        # seq key -> (occurred_at, summary): the session's
        # own calls, kept until they derive (a call read
        # before its session's join derives when the join
        # stands) and marked derived in the Monitor's set.
        self.calls: dict[str, tuple[float, str]] = {}


class SurfaceMonitor:
    """Session-data ingestion by observation (GR #1724):
    the Adapter's ingestion part. ``driver`` is any
    ingestion driver in GR #1723's shape — ``read(cursor)``
    returning the surface's new raw records and the cursor
    advanced over that ground; the Monitor keeps the
    cursor and hands it back each poll. ``sub_contacts``
    maps a lineage root's agent id to its desk's name
    where a deployment declares one; an undeclared lineage
    stands under its presence key (GR #1323). A sink with
    the journal's shape (any object carrying
    ``append(event)``) may be attached; poll() then appends
    every event it derives and still returns them."""

    name = "surfacemonitor"

    def __init__(self, driver=None, *, sub_contacts=None, sink=None):
        self.driver = driver
        self.sub_contacts = dict(sub_contacts or {})
        self.sink = sink
        self._cursor = None
        self._baseline = False
        self._sessions: dict[str, _Session] = {}
        self._handoffs: dict[str, dict] = {}
        self._derived: set[str] = set()

    # -- the kept frontier --

    def frontier(self):
        """The driver cursor as the Monitor keeps it: the
        state a process persists beside its deployment and
        hands back at start, so a restart resumes the read
        where it stopped."""
        return self._cursor

    # -- the scaffolding --

    def _session(self, session_id: str) -> _Session:
        session = self._sessions.get(session_id)
        if session is None:
            session = self._sessions[session_id] = _Session(session_id)
        return session

    def _apply(self, raw: dict) -> None:
        record = raw.get("record")
        if not isinstance(record, dict):
            return
        session = self._session(str(raw.get("session", "")))
        if record.get("type") == "session_header":
            if session.created_at is None:
                session.created_at = _epoch_of(record.get("created_at"))
            return
        if record.get("type") != "item":
            return
        item = record.get("item") or {}
        if record.get("source") == "runtime.subagent_progress":
            parsed = _parse_handoff(str(item.get("text", "")))
            if parsed:
                self._handoffs[parsed["worker"]] = {
                    "status": parsed["status"],
                    "completed_at": parsed["completed_at"],
                }
            return
        if session.created_at is None:
            return
        own = (record.get("row_created_at") or 0) \
            >= session.created_at - OWN_EPSILON
        if not own:
            return  # forked context: never this session's movement
        item_at = _epoch_of(record.get("created_at"))
        if item_at is None:
            return
        session.last_item_at = max(session.last_item_at, item_at)
        itype = item.get("type")
        if itype == "function_call":
            if item.get("name") == "subagent.spawn":
                session.pending_spawns[item.get("call_id", "")] = \
                    _brief_text_of(item)
            summary = activity_summary(item)
            if summary is not None:
                seq = record.get("seq")
                seq_key = str(seq) if seq is not None else f"@{raw.get('at')}"
                session.calls.setdefault(seq_key, (item_at, summary))
        elif itype == "function_call_output":
            brief = session.pending_spawns.pop(item.get("call_id"), None)
            if brief is None:
                return
            try:
                out = json.loads(item.get("output") or "")
            except ValueError:
                out = {}
            child = out.get("agent_id") if isinstance(out, dict) else None
            if not child:
                return
            target = self._session(str(child))
            if not target.parent:
                target.parent = session.session_id
                target.label = derive_label(brief)

    # -- the derivation --

    def _root_of(self, session: _Session) -> str:
        seen: set[str] = set()
        current = session
        while current.parent and current.parent not in seen:
            seen.add(current.session_id)
            parent = self._sessions.get(current.parent)
            if parent is None:
                return current.parent
            current = parent
        return current.session_id

    def _desk_of(self, session: _Session) -> str:
        root = self._root_of(session)
        return self.sub_contacts.get(root) or presence_key(root)

    def _record(self, session: _Session, *, state: str,
                finished_at: float | None = None) -> WorkerRecord:
        return WorkerRecord(
            worker_id=session.session_id,
            sub_contact=self._desk_of(session),
            state=state,
            started_at=session.created_at or 0.0,
            last_heartbeat=session.last_item_at or session.created_at or 0.0,
            finished_at=finished_at,
            label=session.label,
            parent=session.parent,
        )

    def _started_key(self, session: _Session) -> str:
        return (f"worker.started|runtime:{session.session_id}"
                f":started:{session.created_at:.3f}")

    def _finished_stamp(self, session: _Session) -> float:
        finish = session.finish or {}
        return finish.get("completed_at") or session.last_item_at \
            or session.created_at or 0.0

    def _finished_key(self, session: _Session) -> str:
        return (f"worker.finished|runtime:{session.session_id}"
                f":finished:{self._finished_stamp(session):.3f}")

    def _started_event(self, session: _Session, now: float):
        worker = self._record(session, state="running")
        return make_event(
            "worker.started", occurred_at=worker.started_at,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "parent": worker.parent},
            summary=f"Worker {worker.worker_id} started (observed)",
            label=worker.label,
        )

    def _finished_event(self, session: _Session, now: float):
        stamp = self._finished_stamp(session)
        worker = self._record(session, state="finished", finished_at=stamp)
        return make_event(
            "worker.finished", occurred_at=stamp,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{worker.worker_id}:finished:{stamp:.3f}",
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": "",
                  "parent": worker.parent},
            summary=f"Worker {worker.worker_id} finished (observed)",
        )

    def _activity_event(self, session: _Session, seq_key: str,
                        call: tuple[float, str], now: float):
        occurred, summary = call
        return make_event(
            "worker.activity", occurred_at=occurred,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{session.session_id}:activity:{seq_key}",
            source_record={"worker": session.session_id,
                           "seq": seq_key, "summary": summary},
            ingress=self.name,
            sub_contact=self._desk_of(session), worker=session.session_id,
            refs={"parent": session.parent},
            summary=summary,
        )

    def _screen_of(self, session: _Session):
        """The session's screen as it stands: its newest
        own call — the greatest occurred_at among its
        calls, the latest read winning a tie — as
        (seq_key, (occurred_at, summary)), or None where
        the session has no own call to show."""
        best = None
        for seq_key, call in session.calls.items():
            if best is None or call[0] >= best[1][0]:
                best = (seq_key, call)
        return best

    def _screen_key(self, session: _Session, seq_key: str) -> str:
        return (f"worker.screen|runtime:{session.session_id}"
                f":screen:{seq_key}")

    def _screen_event(self, session: _Session, seq_key: str,
                      call: tuple[float, str], now: float):
        occurred, summary = call
        return make_event(
            "worker.screen", occurred_at=occurred,
            observed_at=now, provenance="observed",
            source_key=f"runtime:{session.session_id}:screen:{seq_key}",
            source_record={"worker": session.session_id,
                           "seq": seq_key, "summary": summary},
            ingress=self.name,
            sub_contact=self._desk_of(session), worker=session.session_id,
            refs={"screen_status":
                  "finished" if session.finish is not None else "standing",
                  "parent": session.parent},
            summary=summary,
        )

    def _derive(self, now: float) -> list:
        events = []
        # Handoffs read in any transcript state their
        # worker's finish, wherever the worker's own
        # scaffolding stands.
        for worker_id, finish in self._handoffs.items():
            session = self._sessions.get(worker_id)
            if session is not None and session.finish is None:
                session.finish = finish
        for session in self._sessions.values():
            if not session.parent or session.created_at is None:
                continue  # a root, or a session no spawn output joined
            started_key = self._started_key(session)
            if started_key not in self._derived:
                self._derived.add(started_key)
                events.append(self._started_event(session, now))
            if session.finish is not None:
                finished_key = self._finished_key(session)
                if finished_key not in self._derived:
                    self._derived.add(finished_key)
                    events.append(self._finished_event(session, now))
            for seq_key, call in session.calls.items():
                activity_key = (f"worker.activity|runtime:{session.session_id}"
                                f":activity:{seq_key}")
                if activity_key not in self._derived:
                    self._derived.add(activity_key)
                    events.append(self._activity_event(
                        session, seq_key, call, now))
            screen = self._screen_of(session)
            if screen is not None:
                seq_key, call = screen
                screen_key = self._screen_key(session, seq_key)
                if screen_key not in self._derived:
                    self._derived.add(screen_key)
                    events.append(self._screen_event(
                        session, seq_key, call, now))
        events.sort(key=lambda e: (e.occurred_at, _TYPE_ORDER.get(e.type, 9)))
        return events

    def _baseline_now(self) -> None:
        """The first poll's silent half: every movement the
        standing scaffolding already states is marked
        derived, so nothing standing fires — movement is
        what changes after the baseline."""
        for worker_id, finish in self._handoffs.items():
            session = self._sessions.get(worker_id)
            if session is not None and session.finish is None:
                session.finish = finish
        for session in self._sessions.values():
            if not session.parent or session.created_at is None:
                continue
            self._derived.add(self._started_key(session))
            if session.finish is not None:
                self._derived.add(self._finished_key(session))
            for seq_key in session.calls:
                self._derived.add(
                    f"worker.activity|runtime:{session.session_id}"
                    f":activity:{seq_key}")
            screen = self._screen_of(session)
            if screen is not None:
                self._derived.add(self._screen_key(session, screen[0]))

    # -- the poll --

    def poll(self, now: float) -> list:
        """One Monitor cycle: read the surface through its
        driver, build the scaffolding the new records
        state, and derive the movements that stand new
        since the baseline. Within one process a movement
        is derived once (the derived keys are the Monitor's
        scaffolding); across processes the journal's
        idempotent append on the dedupe key is the
        backstop, and the started/finished keys are the
        runtime adapter's own, so a movement both paths
        derive fires once."""
        if self.driver is None:
            return []
        raw_records, self._cursor = self.driver.read(self._cursor)
        for raw in raw_records:
            self._apply(raw)
        first = not self._baseline
        self._baseline = True
        if first:
            self._baseline_now()
            return []
        events = self._derive(now)
        if self.sink is not None:
            for event in events:
                self.sink.append(event)
        return events


__all__ = ["SurfaceMonitor", "activity_summary"]
