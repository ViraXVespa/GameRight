from __future__ import annotations
import datetime
import json
from gameright.signal.surfacemonitor import SurfaceMonitor, activity_summary


ROOT = "11111111-1111-1111-1111-111111111111"


WORKER = "22222222-2222-2222-2222-222222222222"


WORKER2 = "33333333-3333-3333-3333-333333333333"


def iso(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat()


def header(session: str, at: float) -> dict:
    return {"agent": session, "session": session, "at": 0,
            "record": {"type": "session_header", "version": 1,
                       "session_id": session, "agent_id": session,
                       "created_at": iso(at)}}


def item(session: str, seq: int, at: float, body: dict,
         row_at: float | None = None) -> dict:
    return {"agent": session, "session": session, "at": seq * 10,
            "record": {"type": "item", "seq": seq,
                       "created_at": iso(at),
                       "row_created_at": at if row_at is None else row_at,
                       "item": body}}


def call(session: str, seq: int, at: float, name: str,
         arguments: dict, call_id: str = "") -> dict:
    return item(session, seq, at, {
        "type": "function_call", "name": name, "call_id": call_id,
        "arguments": json.dumps(arguments)})


def spawn(session: str, seq: int, at: float, call_id: str,
          brief: str) -> dict:
    return call(session, seq, at, "subagent.spawn",
                {"message": brief}, call_id=call_id)


def spawn_output(session: str, seq: int, at: float, call_id: str,
                 child: str) -> dict:
    return item(session, seq, at, {
        "type": "function_call_output", "call_id": call_id,
        "output": json.dumps({"ok": True, "agent_id": child})})


def handoff(session: str, seq: int, at: float, worker: str,
            completed: float) -> dict:
    text = ("## Subagent Progress\nupdate_kind: coordinator_completion\n"
            f"worker_agent_id: {worker}\n"
            "worker_agent_status: completed\n"
            f"worker_completed_at_utc: {iso(completed).replace('+00:00', 'Z')}\n")
    return {"agent": session, "session": session, "at": seq * 10,
            "record": {"type": "item", "seq": seq, "created_at": iso(at),
                       "row_created_at": at,
                       "source": "runtime.subagent_progress",
                       "item": {"type": "message", "text": text}}}


class BatchDriver:
    """An ingestion driver in GR #1723's shape over staged
    batches: each read returns the next batch and advances
    the cursor over it."""

    surface = "fixture"

    def __init__(self, batches: list[list[dict]]):
        self.batches = list(batches)

    def read(self, cursor):
        index = int(cursor or 0)
        if index >= len(self.batches):
            return [], index
        return self.batches[index], index + 1


T0 = 1_766_000_000.0  # an arbitrary standing moment


def monitor(batches, **kwargs) -> SurfaceMonitor:
    return SurfaceMonitor(BatchDriver(batches), **kwargs)
