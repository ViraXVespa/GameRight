from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path


DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


REPO = "ViraXVespa/GameRight"


ROOT = "11111111-1111-1111-1111-111111111111"


CHILD = "22222222-2222-2222-2222-222222222222"


T0 = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc).timestamp()


def iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def header(epoch: float) -> dict:
    return {"type": "session_header", "created_at": iso(epoch)}


def item(seq: int, epoch: float, body: dict, *, source: str = "") -> dict:
    row = {"type": "item", "seq": seq, "created_at": iso(epoch),
           "row_created_at": epoch, "item": body}
    if source:
        row["source"] = source
    return row


def spawn_call(call_id: str, brief: str) -> dict:
    return {"type": "function_call", "name": "subagent.spawn",
            "call_id": call_id, "arguments": {"message": brief}}


def spawn_output(call_id: str, child: str) -> dict:
    return {"type": "function_call_output", "call_id": call_id,
            "output": json.dumps({"agent_id": child}), "success": True}


def handoff(worker: str, status: str, completed_epoch: float) -> dict:
    text = ("worker_completion\n"
            f"worker_agent_id: {worker}\n"
            f"worker_agent_status: {status}\n"
            f"worker_completed_at_utc: "
            f"{iso(completed_epoch).replace('+00:00', 'Z')}")
    return {"type": "message", "text": text}


def write_session(root: Path, session_id: str, rows: list[dict]) -> Path:
    path = root / f"agent-{session_id}" / "sessions" / f"{session_id}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows),
                    encoding="utf-8")
    return path


def append_session(path: Path, rows: list[dict]) -> None:
    with path.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")
