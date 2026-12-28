from __future__ import annotations
import json
from ..runtime_source import (
    OWN_EPSILON,
    derive_label,
    presence_key,
)
# The session source's stated forms, shared by import so
# the Monitor's read of a transcript is the source's read:
# the spawn join's brief extraction, the handoff header's
# three fields, and reader-screen-v1's trip.
from ..runtime_source import (
    _KEY_PREFIX,
    _LONG_RUN,
    _SECRET_VALUE,
    _brief_text_of,
    _parse_handoff,
)
from ..sources import WorkerRecord
from .digests import _Session, _epoch_of, activity_summary
from .events import SurfaceEvents


class SurfaceMonitor(SurfaceEvents):
    """Session-data ingestion by observation (GR #1724):
    the Adapter's ingestion part. ``driver`` is any
    ingestion driver in GR #1723's shape — ``read(cursor)``
    returning the surface's new raw records and the cursor
    advanced over that ground; the Monitor keeps the
    cursor and hands it back each poll. ``sub_contacts``
    maps a lineage root's agent id to its desk's name
    where a deployment declares one; an undeclared lineage
    stands under its presence key (GR #1323). A store that
    is one surface's own may instead name its desk once,
    as ``desk`` — every lineage in it stands under it, a
    ``sub_contacts`` entry still overriding — the form
    for a store whose session ids are minted per session,
    where no declaration can name a root in advance
    (GR #2327). ``root_workers`` states the store's shape
    for its parentless sessions: where a root is a desk
    contact whose lifecycle another path carries, they
    derive nothing; where the roots are the surface's own
    work units, they derive their own standing as its
    rows. A sink with the journal's shape (any object
    carrying ``append(event)``) may be attached; poll()
    then appends every event it derives and still
    returns them."""

    name = "surfacemonitor"

    def __init__(self, driver=None, *, sub_contacts=None, sink=None,
                 desk=None, root_workers=False, cursor=None):
        self.driver = driver
        self.sub_contacts = dict(sub_contacts or {})
        self.sink = sink
        self.desk = desk or None
        self.root_workers = bool(root_workers)
        self._cursor = None
        self._baseline = False
        self._sessions: dict[str, _Session] = {}
        self._handoffs: dict[str, dict] = {}
        self._derived: set[str] = set()
        if cursor:
            self._restore(cursor)

    # -- the kept frontier --

    def frontier(self):
        """The state a process persists beside its
        deployment and hands back at start, so a restart
        resumes the derivation where it stopped: the
        driver cursor, and beside it the scaffolding it
        stands on (each session's birth, join, label and
        last movement, the handoffs' finishes, the
        movements already derived) — the agent feed's
        frontier form, so a finish landing after a
        restart still derives for a worker spawned
        before it."""
        return {
            "driver": self._cursor,
            "baseline": self._baseline,
            "sessions": {
                sid: {
                    "created_at": s.created_at,
                    "parent": s.parent,
                    "label": s.label,
                    "last_item_at": s.last_item_at,
                    "finish": s.finish,
                }
                for sid, s in self._sessions.items()
            },
            "handoffs": self._handoffs,
            "derived": sorted(self._derived),
        }

    def _restore(self, frontier) -> None:
        if not isinstance(frontier, dict):
            return
        self._cursor = frontier.get("driver")
        self._baseline = bool(frontier.get("baseline"))
        for sid, state in (frontier.get("sessions") or {}).items():
            session = self._session(str(sid))
            session.created_at = state.get("created_at")
            session.parent = state.get("parent") or ""
            session.label = state.get("label") or ""
            session.last_item_at = state.get("last_item_at") or 0.0
            session.finish = state.get("finish")
        self._handoffs = dict(frontier.get("handoffs") or {})
        self._derived = set(frontier.get("derived") or [])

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
            label = record.get("label")
            if label and not session.label:
                # The header's stated title: a root's label
                # until a spawn's brief names its work (the
                # join overwrites it).
                session.label = str(label)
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
        return self.sub_contacts.get(root) or self.desk \
            or presence_key(root)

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
