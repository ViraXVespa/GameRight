"""The live file-backed runtime source (plan §3.3; issue #1018).

The runtime writes the same record it keeps in its store as
plain files: one folder per agent under a root the deployment
configures, each holding ``sessions/<session>.jsonl`` — one
transcript per session, appended live. This source reads those
files and returns the runtime's workers in ``sources.py``
records, so the runtime adapter's observed poll cross-checks
the reported path against the runtime's own writing, with no
store connection and no agent in the read path. The house
deployment's worker reader (stated on #951) is this
source's specimen; the stated forms below are its, carried
into product form.

- **Folders state workers.** A worker is a session joined
  to a spawner by a spawn record: a parent's transcript carries
  its own ``subagent.spawn`` outputs as JSON carrying the
  child's ``agent_id``, whole — the same id that names the
  child's folder, its session, and its journal ``worker``
  field. Parentage is therefore file-native at any depth, and
  the record's ``parent`` is the spawning session's id.
- **A session's own items state its lifecycle.** A
  transcript opens with items inherited from its parent,
  re-stamped (``created_at`` becomes the forking session's
  birth) while ``row_created_at`` stays invariant. An item is
  the session's own iff ``row_created_at`` >= the session's
  ``created_at`` (−2 s). A forked spawn record can never
  mis-join; a forked call can never stand as the child's
  heartbeat. The last own item's moment is the record's
  ``last_heartbeat``.
- **Finishes state from the parents' handoffs.** The
  runtime writes a completion handoff into the parent's
  transcript at the child's true finish; the source extracts
  the header's three fields (worker id, status word,
  completed-at) and nothing else — the report body is never
  read into a record. The header's status words are looser
  than the store's ("complete" for "completed") and are
  normalized onto the store's vocabulary. A worker with no
  handoff reads ``running``: its death, when it comes, is the
  adapter's heartbeat-missed derivation over the standing
  ``last_heartbeat`` — the one derivation path for death
  (§5 #4), not a second one here.
- **Per-file cursors state the frontier.** Each file is
  read incrementally: the cursor is (byte offset, high-water
  seq), only complete lines are consumed, and ``frontier()``
  exposes where every file's read stands. A fresh process
  re-reads from each file's start and rebuilds the same
  records — the read is a pure function of the files; the
  cursors are its efficiency, never its meaning.
- **The label derives at the join.** A worker's work label is
  derived from its own task brief, which rides the same spawn
  record that joins it (the call's ``items`` text over its
  ``message``): the brief's first heading or substantive line
  (a leading ``TASK:`` / ``[Subagent Task]`` dispatch prefix
  is scaffolding and is stripped), cut at the first clause
  boundary at parenthesis depth zero that leaves a phrase of
  at least three words — a colon flanked by digits is a time,
  not a clause — and passed through reader-screen-v1: a first
  line carrying anything credential-shaped yields NO label,
  and a cut label over the screen's 120-character cap yields
  none either. A name is refused, never trimmed; no label is
  stated where the brief yields no clean first line.
- **Presence is automatic; the declared map only names.**
  Which desk a worker belongs to is read from its lineage
  root. The ``sub_contacts`` map the deployment declares
  (root agent id → desk name) names the desk where it
  speaks — but a lineage the map does not name still stands
  present, under the presence key the lineage itself
  carries: the root's own agent id (``presence_key``).
  Presence never waits on a declaration (GR #1323: the
  Author's correction — it is automatic whenever an agent
  is in the signal chain; configuration names and scopes,
  it never gates). Transcripts state no issue ref, and
  the record carries none.

What this source does not state: the ``worker.activity``
event form. The transcripts carry the calls, and the deployment
reader relays them as activity today; that stream is an event
vocabulary of its own whose product adoption is a separate
stated form (recorded on #1018), not a lifecycle record's
side effect.
"""

from __future__ import annotations

import datetime
import json
import re
import unicodedata
from pathlib import Path

from .sources import WorkerRecord

#: A forked item is the session's own iff its invariant stamp
#: stands at or after the session's birth, inside this epsilon
#: (the reader build's stated grain, #951).
OWN_EPSILON = 2.0

#: The handoff header's status words, normalized onto the
#: store's vocabulary (the reader build's specimen table).
STATUS_WORDS = {"complete": "completed", "completed": "completed",
                "done": "completed", "errored": "errored",
                "failed": "errored", "interrupted": "interrupted",
                "cancelled": "interrupted"}


def _epoch_of(ts: str) -> float:
    return datetime.datetime.fromisoformat(ts).timestamp()


# --- the completion handoff -------------------------------------------------

_HANDOFF_WORKER = re.compile(r"worker_agent_id:\s*([0-9a-f-]{36})")
_HANDOFF_STATUS = re.compile(r"worker_agent_status:\s*(\w+)")
_HANDOFF_DONE = re.compile(
    r"worker_completed_at_utc:\s*([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z?)")


def _parse_handoff(text: str) -> dict | None:
    """The handoff header's three fields, or None where the
    text carries no handoff. The terminal handoff's update_kind
    names its receiver (coordinator_completion in a root's
    transcript, worker_completion in a worker-parent's); the
    header's fields are the same in both."""
    if "coordinator_completion" not in text[:800] \
            and "worker_completion" not in text[:800]:
        return None
    head = text[:1200]
    worker = _HANDOFF_WORKER.search(head)
    status = _HANDOFF_STATUS.search(head)
    if not worker or not status:
        return None
    completed = None
    done = _HANDOFF_DONE.search(head)
    if done:
        try:
            completed = _epoch_of(done.group(1).replace("Z", "+00:00"))
        except Exception:
            completed = None
    return {"worker": worker.group(1),
            "status": STATUS_WORDS.get(status.group(1), status.group(1)),
            "completed_at": completed}


# --- the work label (the reader's stated form, #951) ------------------------

_HEADING_LINE = re.compile(r"^#{1,6}\s+(.*\S)\s*$")
_DISPATCH_PREFIX = re.compile(r"^(?:TASK:\s*|\[Subagent Task\]\s*:?\s*)")
_LABEL_BOUNDARIES = ("—", ";", ":", ",")
_LABEL_MIN_WORDS = 3
_LABEL_CAP = 120

# reader-screen-v1's trip, over the candidate line whole.
_SECRET_VALUE = re.compile(
    r"(?i)\b(token|secret|password|passwd|api[-_ ]?key|authorization"
    r"|bearer|credential)\b\s*[:=]\s*[A-Za-z0-9_\-./+]{8,}")
_LONG_RUN = re.compile(r"\b[A-Za-z0-9+=_-]{40,}\b")
_KEY_PREFIX = re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{8,}"
                         r"|\bsk-[A-Za-z0-9]{8,}")


def _brief_text_of(call_item: dict) -> str:
    """The spawn call's own task text: the text item of its
    ``items`` where one stands (the spawn form states
    items over message), else its ``message``."""
    args = call_item.get("arguments")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = {}
    if not isinstance(args, dict):
        return ""
    items = args.get("items")
    if isinstance(items, list):
        for entry in items:
            if isinstance(entry, dict) and entry.get("type") == "text":
                text = entry.get("text")
                if isinstance(text, str) and text.strip():
                    return text
    message = args.get("message")
    return message if isinstance(message, str) else ""


def _label_candidate(brief: str) -> str:
    """The brief's first heading or substantive line. Blank
    lines are skipped; a heading yields its heading text; a
    leading dispatch prefix is scaffolding, and a line the
    prefix exhausts yields to the next line."""
    for raw in brief.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = _HEADING_LINE.match(line)
        if heading:
            return heading.group(1).strip()
        candidate = _DISPATCH_PREFIX.sub("", line).strip()
        if candidate:
            return candidate
    return ""


def _clause_cut(line: str) -> str:
    """The line at its first clause boundary: the first
    boundary mark at parenthesis depth zero whose prefix
    carries at least the fragment floor. A colon flanked by
    digits is a time, not a clause. No fitting boundary: the
    line stands whole."""
    depth = 0
    for index, char in enumerate(line):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth = max(0, depth - 1)
        elif char in _LABEL_BOUNDARIES and depth == 0:
            if char == ":" and 0 < index < len(line) - 1 \
                    and line[index - 1].isdigit() \
                    and line[index + 1].isdigit():
                continue
            prefix = line[:index].rstrip()
            if len(prefix.split()) >= _LABEL_MIN_WORDS:
                return prefix
    return line


def derive_label(brief: str) -> str:
    """A worker's work label from its own task brief, or ""
    where the brief states none: no brief, no clean first
    line, a first line carrying anything credential-shaped
    (the screen trips on the whole line, never just the cut),
    or a cut label over the screen's cap."""
    if not brief or not brief.strip():
        return ""
    candidate = _label_candidate(brief)
    if not candidate:
        return ""
    screened = "".join(
        ch for ch in candidate
        if unicodedata.category(ch) not in ("Cf", "Cc"))
    screened = " ".join(screened.split())
    if not screened:
        return ""
    if (_SECRET_VALUE.search(screened) or _LONG_RUN.search(screened)
            or _KEY_PREFIX.search(screened)):
        return ""
    cut = _clause_cut(screened)
    if cut.endswith("."):
        cut = cut[:-1].rstrip()
    if not cut or len(cut) > _LABEL_CAP:
        return ""
    return cut


# --- the source ---------------------------------------------------------------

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
