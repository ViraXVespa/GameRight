from __future__ import annotations
import json
import subprocess
from ..sources import (
    CommentRecord,
    IssueRecord,
    JobRecord,
    PRRecord,
)


class CommandQueueSource:
    """The live queue source: runs the deployment's configured queue
    command and reads its JSON status. The argv is configuration —
    this module hard-codes no host, no path, no checkout (§3.2
    leaves the queue itself alone)."""

    def __init__(self, argv: list[str]):
        self.argv = argv

    def jobs(self) -> list[JobRecord]:
        proc = subprocess.run(self.argv, capture_output=True, text=True, check=True)
        payload = json.loads(proc.stdout)
        jobs = []
        for raw in payload.get("jobs", []):
            jobs.append(
                JobRecord(
                    id=str(raw["id"]), state=raw.get("state", ""),
                    kind=raw.get("kind", ""), issue_ref=raw.get("issue_ref", ""),
                    submitted_at=float(raw.get("submitted_at", 0.0)),
                    started_at=raw.get("started_at"), finished_at=raw.get("finished_at"),
                    restarts=int(raw.get("restarts", 0)),
                )
            )
        return jobs


_GATE_STATE_WORDS = {
    "WAITING": "held",
    "PARKED": "parked",
    "RELEASED": "released",
    "CLOSED": "closed",
    "REMOVED": "closed",
}


def parse_gates_registry(text: str) -> list[GateRecord]:
    """The house gates registry's form: ``## G-N · title`` sections
    whose ``State:`` line opens with the vocabulary word."""
    gates: list[GateRecord] = []
    current: GateRecord | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            head = line[3:].strip()
            gate_id = head.split("·")[0].strip().split()[0] if head else ""
            if gate_id.startswith("G-"):
                current = GateRecord(gate_id=gate_id, title=head, state="held")
                gates.append(current)
            else:
                current = None
            continue
        if current is not None and "**State:**" in line:
            tail = line.split("**State:**", 1)[1].strip()
            word = tail.split()[0].strip("—- ").upper() if tail else ""
            current.state = _GATE_STATE_WORDS.get(word, current.state)
        if current is not None and "**Held work:**" in line:
            current.held_work = line.split("**Held work:**", 1)[1].strip()
    return gates
