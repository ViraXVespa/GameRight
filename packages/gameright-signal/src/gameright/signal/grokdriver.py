"""The Grok Build ingestion driver (GR #1742): the
Surface Monitor's second driver, standing beside the Muse
driver in the Monitor's driver shape (GR #1723's shape —
``read(cursor)`` returns the surface's new raw records
past the cursor and the cursor advanced over exactly that
ground), so the Monitor observes Grok Build unchanged.

Grok Build keeps its session store on its own machine at
``%UserProfile%/.grok/sessions`` — the layout the Author's
Question 4 answer names: organized first by working
directory and second by session id in subdirs of the
working directory. A session directory carries the whole
record the driver reads, and only that record:

- ``summary.json`` states the session itself: its id
  (``info.id``), its birth (``created_at``), its working
  directory. The driver's session header translates it.
- ``subagents/<child>/meta.json`` is the surface's own
  spawn record, one per child a session spawned: the
  child's ids, its brief (``prompt``), its start
  (``started_at``), and — when the child has finished —
  its ``status`` and ``completed_at``. The driver
  translates it into the spawn call and its output that
  join the child to its parent (the brief riding the
  call, as the Muse shape carries it, so the Monitor's
  stated label derivation reads it unchanged), and into
  the completion handoff in the parent's stream, its
  header's fields alone — the child's report body is
  never read into a record, here as everywhere in this
  system.
- ``updates.jsonl`` is the session's own update stream;
  its ``tool_call`` entries state the session's tool
  calls with their moment and their raw input, and the
  driver translates those into the function-call items
  the Monitor's activity derivation reads. A session
  whose store carries no ``updates.jsonl`` states no
  activity; its lifecycle still derives. The chat
  history carries no per-record moment and is not read.

The stated forms, in the standing sources' discipline:

* **Headers precede items.** The Monitor drops a
  session's items read before its birth stands, so a
  read emits every new session's header before any item
  in its stream — and a spawn's pair only once its
  parent's header stands.
* **A meta-named child stands even off-store.** A child
  whose own session directory stands outside the store
  the driver is pointed at (a pruned store, a partial
  copy) still has its birth stated — by its spawn
  record's ``started_at`` — so its movement derives;
  where its own directory stands in the store, its
  summary states the birth and the meta states only the
  join and the finish.
* **Per-file cursors state the frontier.** The update
  stream is read incrementally by byte offset, complete
  lines only; a rewritten (shrunk) file resyncs from its
  start, as the session-file source resyncs. The cursor
  is the read's efficiency, never its meaning: a fresh
  read from no cursor rebuilds the same record stream.
* **The store is read, never written.** The driver opens
  three file kinds and nothing else — no terminal logs,
  no chat text beyond the brief the spawn record itself
  carries. Pointed at a live store by the deployment's
  route or at a copied store in a test, it reads the
  same shape the same way.

GR #1724 landed the Monitor with this surface staged
behind its driver, on the framing that no Grok store
stands on the Monitor's machine; the Author's correction
struck the framing — *not on this VM* is not *not
available* — and this driver is the remainder carried
into build: written from the surface's own specimens
(the extracted session trees she sent), and confirmed
against the live store on the GPU host, with the
confirmation's outcome on GR #1742's face.

The driver also stands as the Surface Adapter app's
grok-build ingestion driver (GR #1749): it subclasses
the landed ``IngestionDriver`` and carries both halves —
the read above, and ``make_ingestible`` turning one raw
record into a ``surface.record`` envelope event in the
Muse driver's form, keyed on the record's own identity —
and its factory stands registered, so ``adapter_for``
builds the surface's Adapter from the same app as every
surface. The app's half consumes the driver's own raw
records; it introduces no second read of the store, and
the Monitor's observation over the read half stands
unchanged. The surface carries the ingestion half only:
no realization driver stands for it yet.
"""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

from .envelope import make_event
from .surfaceadapter import (
    IngestionDriver, SurfaceAdapter, register_driver,
)

SURFACE = "grok-build"

#: Grok's ISO stamps carry nanosecond fractions; the
#: parse normalizes the fraction to microseconds.
_FRACTION = re.compile(r"(\.\d{6})\d+")


def _epoch_of(ts) -> float | None:
    if not ts:
        return None
    try:
        text = _FRACTION.sub(r"\1", str(ts)).replace("Z", "+00:00")
        return datetime.datetime.fromisoformat(text).timestamp()
    except (TypeError, ValueError):
        return None


def _iso_z(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


class GrokBuildDriver(IngestionDriver):
    """An ingestion driver over a Grok Build session
    store: ``root`` is the sessions folder (one working-
    directory folder per directory the surface worked in,
    one session folder per session inside it). It is
    configuration, as the session-file source's root is —
    this module hard-codes no host path."""

    surface = SURFACE

    def __init__(self, root):
        self.root = Path(root)

    # -- discovery --

    def _session_dirs(self) -> dict[str, tuple[Path, dict]]:
        """session id -> (directory, summary): a session
        directory is one carrying summary.json, standing
        under a working-directory folder (or, in a partial
        copy, directly under the root)."""
        found: dict[str, tuple[Path, dict]] = {}
        if not self.root.is_dir():
            return found
        candidates: list[Path] = []
        for entry in sorted(self.root.iterdir()):
            if not entry.is_dir():
                continue
            if (entry / "summary.json").is_file():
                candidates.append(entry)
                continue
            for sub in sorted(entry.iterdir()):
                if sub.is_dir() and (sub / "summary.json").is_file():
                    candidates.append(sub)
        for path in candidates:
            summary = _load_json(path / "summary.json")
            if not isinstance(summary, dict):
                continue
            info = summary.get("info") or {}
            sid = info.get("id") or path.name
            found.setdefault(str(sid), (path, summary))
        return found

    def _metas(self, session_dir: Path) -> list[tuple[str, Path, dict]]:
        """(child id, meta path, meta) per spawn record a
        session directory carries, in child-id order."""
        subs = session_dir / "subagents"
        if not subs.is_dir():
            return []
        out = []
        for child_dir in sorted(subs.iterdir()):
            meta_path = child_dir / "meta.json"
            if not meta_path.is_file():
                continue
            meta = _load_json(meta_path)
            if not isinstance(meta, dict):
                continue
            child = str(meta.get("child_session_id")
                        or meta.get("subagent_id") or child_dir.name)
            out.append((child, meta_path, meta))
        return out

    # -- record forms --

    @staticmethod
    def _header(session_id: str, birth: float) -> dict:
        return {"agent": session_id, "session": session_id, "at": 0,
                "record": {"type": "session_header", "version": 1,
                           "session_id": session_id,
                           "agent_id": session_id,
                           "created_at": _iso_z(birth)}}

    @staticmethod
    def _item(session_id: str, seq: int, at: float, body: dict,
              source: str | None = None) -> dict:
        record = {"type": "item", "seq": seq,
                  "created_at": _iso_z(at), "row_created_at": at,
                  "item": body}
        if source:
            record["source"] = source
        return {"agent": session_id, "session": session_id,
                "at": seq, "record": record}

    # -- the read --

    def read(self, cursor):
        """The surface's new raw records past ``cursor``
        and the cursor advanced over exactly that ground:
        headers for sessions first seen, spawn joins and
        completion handoffs from the parents' spawn
        records, and tool-call items from each session's
        update stream — in the order the Monitor's
        derivation states (headers before any item in a
        session's stream)."""
        state = json.loads(json.dumps(cursor)) if cursor else {}
        sessions_state: dict = state.setdefault("sessions", {})
        joins_state: dict = state.setdefault("joins", {})
        headers_done: set = set(state.setdefault("headers", []))

        def session_state(sid: str) -> dict:
            return sessions_state.setdefault(
                sid, {"seq": 0, "updates_offset": 0})

        def next_seq(sid: str) -> int:
            entry = session_state(sid)
            entry["seq"] += 1
            return entry["seq"]

        discovered = self._session_dirs()
        births: dict[str, float] = {}
        headers: list[dict] = []
        joins: list[dict] = []
        handoffs: list[dict] = []
        activity: list[dict] = []

        # Births first: a session whose summary states no
        # birth states nothing this read.
        for sid, (_path, summary) in sorted(discovered.items()):
            birth = _epoch_of(summary.get("created_at"))
            if birth is not None:
                births[sid] = birth
        for sid, birth in sorted(births.items()):
            if sid not in headers_done:
                headers_done.add(sid)
                headers.append(self._header(sid, birth))

        # Spawn records: the join at first sight, the
        # finish when the record states it.
        for parent_sid, (parent_dir, _summary) in sorted(
                discovered.items()):
            if parent_sid not in births:
                continue  # no header stands; its items would drop
            for child, meta_path, meta in self._metas(parent_dir):
                key = f"{parent_sid}/{child}"
                entry = joins_state.setdefault(
                    key, {"join": False, "finish": False})
                started = _epoch_of(meta.get("started_at"))
                if not entry["join"]:
                    if started is None:
                        continue
                    if child not in headers_done:
                        # The child's own directory stands
                        # outside this store; its spawn
                        # record states its birth.
                        headers_done.add(child)
                        headers.append(self._header(child, started))
                    call_id = f"grok:{child}"
                    brief = meta.get("prompt")
                    joins.append(self._item(
                        parent_sid, next_seq(parent_sid), started,
                        {"type": "function_call",
                         "name": "subagent.spawn", "call_id": call_id,
                         "arguments": json.dumps(
                             {"message": brief}
                             if isinstance(brief, str) else {})}))
                    joins.append(self._item(
                        parent_sid, next_seq(parent_sid), started,
                        {"type": "function_call_output",
                         "call_id": call_id,
                         "output": json.dumps(
                             {"ok": True, "agent_id": child})}))
                    entry["join"] = True
                if not entry["finish"]:
                    completed = _epoch_of(meta.get("completed_at"))
                    if completed is None:
                        continue
                    status = str(meta.get("status") or "completed")
                    text = (
                        "## Subagent Progress\n"
                        "update_kind: coordinator_completion\n"
                        f"worker_agent_id: {child}\n"
                        f"worker_agent_status: {status}\n"
                        f"worker_completed_at_utc: {_iso_z(completed)}\n")
                    handoffs.append(self._item(
                        parent_sid, next_seq(parent_sid), completed,
                        {"type": "message", "text": text},
                        source="runtime.subagent_progress"))
                    entry["finish"] = True

        # Activity: each session's update stream, read
        # incrementally past the kept offset.
        for sid, (session_dir, _summary) in sorted(discovered.items()):
            updates = session_dir / "updates.jsonl"
            if not updates.is_file():
                continue
            entry = session_state(sid)
            offset = entry["updates_offset"]
            try:
                size = updates.stat().st_size
            except Exception:
                continue
            if size < offset:
                offset = 0  # a rewritten stream resyncs
            if size == offset:
                continue
            with updates.open("rb") as fh:
                fh.seek(offset)
                chunk = fh.read()
            cut = chunk.rfind(b"\n")
            if cut < 0:
                continue  # only a partial line stands; it waits
            entry["updates_offset"] = offset + cut + 1
            for raw in chunk[:cut].split(b"\n"):
                if not raw.strip() or b'"tool_call"' not in raw:
                    continue  # only a tool_call update states a call
                try:
                    row = json.loads(raw)
                except Exception:
                    continue
                update = (row.get("params") or {}).get("update") or {}
                if update.get("sessionUpdate") != "tool_call":
                    continue
                stamp = row.get("timestamp_us")
                at = (stamp / 1_000_000 if isinstance(stamp, (int, float))
                      else _epoch_of(row.get("timestamp")))
                if at is None:
                    continue
                tool = (update.get("_meta") or {}).get("x.ai/tool") or {}
                name = tool.get("name") or update.get("title")
                if not name:
                    continue
                raw_input = update.get("rawInput")
                activity.append(self._item(
                    sid, next_seq(sid), at,
                    {"type": "function_call", "name": str(name),
                     "call_id": str(update.get("toolCallId") or ""),
                     "arguments": json.dumps(raw_input)
                     if isinstance(raw_input, dict) else "{}"}))

        state["headers"] = sorted(headers_done)
        return headers + joins + handoffs + activity, state

    def make_ingestible(self, raw, now: float):
        """One raw record made ingestible for the Adapter
        app: a ``surface.record`` envelope event in the
        Muse driver's form. The record's own identity —
        session, and the record's seq where it carries one
        (its stream position where it does not) — keys the
        event, so the same record read twice keys
        identically and the journal takes it once. Only
        the identity rides the event: an item's body — a
        completion handoff's text among it — is never read
        into the record the event carries, here as
        everywhere in this system. What a record *means*
        is the Monitor's derivation over the read half,
        not this half's."""
        record = raw["record"]
        item = record.get("item")
        item_type = item.get("type", "") if isinstance(item, dict) else ""
        record_type = str(record.get("type", ""))
        seq = record.get("seq")
        seq_key = str(seq) if seq is not None else f"@{raw['at']}"
        identity = {
            "agent": raw["agent"], "session": raw["session"],
            "seq": seq_key, "type": record_type, "item_type": item_type,
            "created_at": record.get("created_at", ""),
        }
        occurred = _epoch_of(record.get("created_at"))
        return make_event(
            "surface.record",
            occurred_at=occurred if occurred is not None else now,
            observed_at=now, provenance="observed",
            source_key=f"{SURFACE}:{raw['agent']}:{raw['session']}:{seq_key}",
            source_record=identity, ingress=SURFACE,
            refs={"surface": SURFACE, "agent": raw["agent"],
                  "session": raw["session"], "record_type": record_type,
                  "item_type": item_type},
            summary=f"Grok Build session {raw['session'][:8]} record "
                    f"{record_type}"
                    + (f" ({item_type})" if item_type else ""),
        )


def factory(root=None, journal=None, deliver=None, cursor=None) -> SurfaceAdapter:
    """The Grok Build surface's Adapter: this driver under
    the one app — the registration ``adapter_for`` builds
    from. Without a named root the store is the surface's
    own on its machine, ``~/.grok/sessions``."""
    return SurfaceAdapter(
        SURFACE, ingestion=GrokBuildDriver(
            root if root else Path.home() / ".grok" / "sessions"),
        journal=journal, deliver=deliver, cursor=cursor)


register_driver(SURFACE, factory)


__all__ = ["GrokBuildDriver", "SURFACE", "factory"]
