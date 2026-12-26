from __future__ import annotations
import datetime
import json
import os
from pathlib import Path


PARENT = "11111111-1111-4111-8111-111111111111"


CHILD = "22222222-2222-4222-8222-222222222222"


T0 = 1_766_000_000.0


def iso(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat()


def grok_iso(epoch: float) -> str:
    """The surface's own stamp form: Z with a nanosecond
    fraction."""
    base = datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    return f"{base}.{int((epoch % 1) * 1_000_000):06d}000Z"


def iso_z(epoch: float) -> str:
    """The driver's own item-stamp form: UTC isoformat
    with the Z suffix."""
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def write_session(store: Path, workdir: str, sid: str, birth: float,
                  updates: list[dict] | None = None) -> Path:
    session_dir = store / workdir / sid
    session_dir.mkdir(parents=True, exist_ok=True)
    (session_dir / "summary.json").write_text(json.dumps({
        "info": {"id": sid, "cwd": f"C:\\work\\{workdir}"},
        "created_at": grok_iso(birth),
        "updated_at": grok_iso(birth)}), encoding="utf-8")
    if updates is not None:
        (session_dir / "updates.jsonl").write_text(
            "".join(json.dumps(u) + "\n" for u in updates),
            encoding="utf-8")
    return session_dir


def tool_call(call_id: str, name: str, raw: dict, at: float) -> dict:
    return {"timestamp": int(at), "timestamp_us": int(at * 1_000_000),
            "method": "_x.ai/session/update",
            "params": {"sessionId": "",
                       "update": {"sessionUpdate": "tool_call",
                                  "toolCallId": call_id, "title": name,
                                  "rawInput": raw,
                                  "_meta": {"x.ai/tool": {"name": name}}}}}


def write_meta(parent_dir: Path, child: str, *, prompt: str,
               started: float, status: str = "running",
               completed: float | None = None) -> Path:
    meta_dir = parent_dir / "subagents" / child
    meta_dir.mkdir(parents=True, exist_ok=True)
    meta = {"subagent_id": child, "parent_session_id": "",
            "child_session_id": child, "subagent_type": "general-purpose",
            "description": "Fixture work", "prompt": prompt,
            "status": status, "started_at": grok_iso(started)}
    if completed is not None:
        meta["completed_at"] = grok_iso(completed)
    path = meta_dir / "meta.json"
    path.write_text(json.dumps(meta), encoding="utf-8")
    return path


class ListJournal:
    def __init__(self):
        self.events = []

    def append(self, event):
        self.events.append(event)


SPECIMENS = (Path(os.path.expanduser(
    "~/workspace/goals/agent-coordination-system-on-github-projects"
    "/hidden_files/grok-session-2026-12-21/extracted/dd/repos")))


SPEC_PARENT = "01a296fd-9b2c-7a20-a831-98f28a1254ed"


SPEC_CHILD = "01a29747-fe04-7971-9e25-073a76cc964a"


class BatchDriver:
    """The Monitor tests' staging form: staged batches
    over a fixed record stream."""

    surface = "fixture"

    def __init__(self, batches):
        self.batches = list(batches)

    def read(self, cursor):
        index = int(cursor or 0)
        if index >= len(self.batches):
            return [], index
        return self.batches[index], index + 1
