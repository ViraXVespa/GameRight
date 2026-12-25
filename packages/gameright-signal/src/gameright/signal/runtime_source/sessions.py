from __future__ import annotations
import json
from pathlib import Path
from ..sources import WorkerRecord
from .handoff import OWN_EPSILON, _epoch_of, _parse_handoff
from .labels import _brief_text_of, derive_label


def presence_key(root_agent_id: str) -> str:
    """The presence key of a lineage no declared map names
    (GR #1323): the root's own agent id, the one identity
    the substrate itself carries for the lineage. A desk
    stands present under this key from its chain activity
    alone; a deployment's ``sub_contacts`` declaration may
    name it properly, and the naming replaces the key —
    presence never waits on it."""
    return root_agent_id


class _Session:
    """One transcript's accumulated read: the header's birth,
    the last own item's moment, the joins and the finish the
    files state. Raw arguments never persist here — a
    pending spawn call keeps only its brief's text, and only
    until its output joins or the frontier passes it."""

    def __init__(self, session_id: str, path: Path):
        self.session_id = session_id
        self.path = path
        self.offset = 0
        self.last_seq = 0
        self.created_at: float | None = None
        self.last_item_at = 0.0
        self.parent = ""
        self.label = ""
        self.finish: dict | None = None  # {status, completed_at}
        self._pending_spawns: dict[str, str] = {}  # call_id -> brief


class SessionFilesSource:
    """``RuntimeSource`` over the runtime's session files: the
    live, file-backed read §3.3's observed path cross-checks
    against. ``root`` is the agents directory (one ``agent-<id>``
    folder per agent, each holding its ``sessions``); it is
    configuration, as the queue source's argv is — this module
    hard-codes no host path. ``sub_contacts`` maps a lineage
    root's agent id to its desk's name, where a deployment
    declares one; an undeclared lineage stands under its
    presence key instead (``presence_key``)."""

    def __init__(self, root, sub_contacts: dict[str, str] | None = None):
        self.root = Path(root)
        # The declared map is a naming layer over an
        # automatic presence (GR #1323): a root it names
        # stands under that name; a root it does not name
        # stands under its presence key, never nowhere.
        self.sub_contacts = dict(sub_contacts or {})
        self._sessions: dict[str, _Session] = {}
        self._handoffs: dict[str, dict] = {}  # worker id -> finish

    # -- the frontier --

    def frontier(self) -> dict[str, dict]:
        """Where every file's read stands: byte offset and
        high-water seq per session — the cursors the next read
        resumes from."""
        return {sid: {"offset": s.offset, "last_seq": s.last_seq}
                for sid, s in sorted(self._sessions.items())}

    # -- discovery and incremental reading --

    def _discover(self) -> None:
        if not self.root.is_dir():
            return
        for folder in sorted(self.root.glob("agent-*")):
            sessions_dir = folder / "sessions"
            if not sessions_dir.is_dir():
                continue
            for path in sorted(sessions_dir.glob("*.jsonl")):
                sid = path.stem
                if sid not in self._sessions:
                    self._sessions[sid] = _Session(sid, path)

    def _read_new(self, session: _Session) -> list[dict]:
        try:
            size = session.path.stat().st_size
        except Exception:
            return []
        if size < session.offset:
            session.offset = 0  # a compaction rewrite: resync
        if size == session.offset:
            return []
        with session.path.open("rb") as fh:
            fh.seek(session.offset)
            chunk = fh.read()
        cut = chunk.rfind(b"\n")
        if cut < 0:
            return []  # only a partial line stands; it waits
        session.offset += cut + 1
        rows = []
        for raw in chunk[:cut].split(b"\n"):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except Exception:
                continue
            rows.append(row)
            seq = row.get("seq")
            if isinstance(seq, int):
                session.last_seq = seq
        return rows

    def _apply(self, session: _Session, rows: list[dict]) -> None:
        for row in rows:
            if row.get("type") == "session_header":
                if session.created_at is None:
                    try:
                        session.created_at = _epoch_of(row["created_at"])
                    except Exception:
                        pass
                continue
            if row.get("type") != "item":
                continue
            item = row.get("item") or {}
            if row.get("source") == "runtime.subagent_progress":
                parsed = _parse_handoff(str(item.get("text", "")))
                if parsed:
                    self._handoffs[parsed["worker"]] = {
                        "status": parsed["status"],
                        "completed_at": parsed["completed_at"],
                    }
                continue
            if session.created_at is None:
                continue
            own = row.get("row_created_at", 0) >= session.created_at - OWN_EPSILON
            if not own:
                continue  # forked context: never this session's movement
            try:
                item_at = _epoch_of(row["created_at"])
            except Exception:
                continue
            session.last_item_at = max(session.last_item_at, item_at)
            itype = item.get("type")
            if itype == "function_call" and item.get("name") == "subagent.spawn":
                session._pending_spawns[item.get("call_id", "")] = _brief_text_of(item)
            elif itype == "function_call_output":
                brief = session._pending_spawns.pop(item.get("call_id"), None)
                if brief is None:
                    continue
                try:
                    out = json.loads(item.get("output") or "")
                except Exception:
                    out = {}
                child = out.get("agent_id") if isinstance(out, dict) else None
                if not child:
                    continue
                target = self._sessions.get(child)
                if target is not None and not target.parent:
                    target.parent = session.session_id
                    target.label = derive_label(brief)

    def _refresh(self) -> None:
        self._discover()
        for session in self._sessions.values():
            rows = self._read_new(session)
            if rows:
                self._apply(session, rows)
        # Handoffs read in any transcript state their
        # worker's finish, wherever the worker's own file stands.
        for worker_id, finish in self._handoffs.items():
            session = self._sessions.get(worker_id)
            if session is not None and session.finish is None:
                session.finish = finish

    # -- the read --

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

    def workers(self) -> list[WorkerRecord]:
        self._refresh()
        out: list[WorkerRecord] = []
        for session in self._sessions.values():
            if not session.parent:
                continue  # a root, or a session no spawn output joined
            if session.created_at is None:
                continue
            finish = session.finish
            root = self._root_of(session)
            out.append(WorkerRecord(
                worker_id=session.session_id,
                sub_contact=self.sub_contacts.get(root)
                or presence_key(root),
                state="finished" if finish else "running",
                started_at=session.created_at,
                last_heartbeat=session.last_item_at or session.created_at,
                finished_at=(finish["completed_at"] or session.last_item_at
                             or session.created_at) if finish else None,
                label=session.label,
                parent=session.parent,
            ))
        return sorted(out, key=lambda w: w.worker_id)
