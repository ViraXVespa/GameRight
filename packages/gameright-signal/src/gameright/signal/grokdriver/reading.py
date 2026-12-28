from __future__ import annotations
import json
from ..envelope import make_event
from .helpers import SURFACE, _epoch_of, _iso_z


class TranscriptRead:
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
        titles: dict[str, str] = {}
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
            title = summary.get("session_summary") \
                or summary.get("generated_title")
            if isinstance(title, str) and title.strip():
                titles[sid] = title.strip().splitlines()[0]
        for sid, birth in sorted(births.items()):
            if sid not in headers_done:
                headers_done.add(sid)
                headers.append(self._header(
                    sid, birth, titles.get(sid, "")))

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
