"""The live file-backed runtime source (issue #1018): the
runtime's session files read into WorkerRecords — folders
stating workers, spawn outputs joining parentage, forked
context excluded by the invariant stamp, finishes stated
from the parents' handoffs, labels derived at the join under
the reader's rule. The fixture transcripts are written in the
runtime's own file shape, as the deployment reader reads them.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from gameright.signal.runtime_source import SessionFilesSource, derive_label

ROOT = "11111111-1111-1111-1111-111111111111"
CHILD = "22222222-2222-2222-2222-222222222222"
CHILD2 = "33333333-3333-3333-3333-333333333333"
GRANDCHILD = "44444444-4444-4444-4444-444444444444"
CHILD3 = "55555555-5555-5555-5555-555555555555"

T0 = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc).timestamp()


def iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def header(epoch: float) -> dict:
    return {"type": "session_header", "created_at": iso(epoch)}


def item(seq: int, epoch: float, body: dict, *, row_epoch: float | None = None,
         source: str = "") -> dict:
    row = {"type": "item", "seq": seq, "created_at": iso(epoch),
           "row_created_at": epoch if row_epoch is None else row_epoch,
           "item": body}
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
            f"worker_completed_at_utc: {iso(completed_epoch).replace('+00:00', 'Z')}")
    return {"type": "message", "text": text}


def write_session(root: Path, session_id: str, rows: list[dict]) -> Path:
    path = root / f"agent-{session_id}" / "sessions" / f"{session_id}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def build_tree(tmp_path: Path) -> Path:
    root = tmp_path / "agents"
    write_session(root, ROOT, [
        header(T0),
        item(1, T0 + 5, spawn_call("c1", "Build the runtime source, in product form")),
        item(2, T0 + 6, spawn_output("c1", CHILD)),
        item(3, T0 + 7, spawn_call("c2", "Watch the queue drain slowly")),
        item(4, T0 + 8, spawn_output("c2", CHILD2)),
        item(5, T0 + 9, spawn_call("c3", "token: abcdefgh12345678 do the thing")),
        item(6, T0 + 10, spawn_output("c3", CHILD3)),
        item(7, T0 + 1800, handoff(CHILD, "complete", T0 + 1700),
             source="runtime.subagent_progress"),
    ])
    write_session(root, CHILD, [
        header(T0 + 10),
        # Forked context: inherited from the parent, re-stamped at
        # this session's birth, invariant stamp an hour older.
        item(1, T0 + 10, {"type": "function_call", "name": "exec",
                          "call_id": "inherited", "arguments": {}},
             row_epoch=T0 - 3600),
        item(2, T0 + 10, spawn_output("forked-spawn", GRANDCHILD),
             row_epoch=T0 - 3600),
        item(3, T0 + 60, {"type": "function_call", "name": "read",
                          "call_id": "r1", "arguments": {"path": "x.py"}}),
        item(4, T0 + 90, spawn_call("g1", "Check the child's own work")),
        item(5, T0 + 95, spawn_output("g1", GRANDCHILD)),
        item(6, T0 + 120, {"type": "message", "role": "assistant", "text": "done"}),
    ])
    write_session(root, CHILD2, [
        header(T0 + 20),
        item(1, T0 + 200, {"type": "function_call", "name": "exec",
                            "call_id": "e1", "arguments": {"command": "ls"}}),
    ])
    write_session(root, CHILD3, [
        header(T0 + 30),
        item(1, T0 + 40, {"type": "message", "role": "assistant", "text": "hi"}),
    ])
    write_session(root, GRANDCHILD, [
        header(T0 + 100),
        item(1, T0 + 300, {"type": "message", "role": "assistant", "text": "working"}),
    ])
    return root


def by_id(workers):
    return {w.worker_id: w for w in workers}


def test_workers_join_parentage_labels_and_finishes(tmp_path):
    source = SessionFilesSource(build_tree(tmp_path), sub_contacts={ROOT: "GameRight desk"})
    workers = by_id(source.workers())
    assert set(workers) == {CHILD, CHILD2, CHILD3, GRANDCHILD}  # the root is no worker

    child = workers[CHILD]
    assert child.parent == ROOT
    assert child.sub_contact == "GameRight desk"
    assert child.started_at == T0 + 10
    assert child.last_heartbeat == T0 + 120  # the forked item never counts
    assert child.state == "finished"  # the parent's handoff states it
    assert child.finished_at == T0 + 1700
    assert child.label == "Build the runtime source"  # clause cut at the comma

    running = workers[CHILD2]
    assert running.state == "running" and running.finished_at is None
    assert running.label == "Watch the queue drain slowly"
    assert running.last_heartbeat == T0 + 200

    screened = workers[CHILD3]
    assert screened.label == ""  # a credential-shaped first line yields no label

    grandchild = workers[GRANDCHILD]
    assert grandchild.parent == CHILD  # joined by the child's OWN spawn output…
    assert grandchild.sub_contact == "GameRight desk"  # …under the root's desk
    assert grandchild.state == "running"


def test_an_undeclared_lineage_stands_under_its_presence_key(tmp_path):
    # GR #1323: presence is automatic — a lineage no declared
    # map names is not desk-less. Its workers carry the
    # lineage's presence key (the root's own agent id), at
    # every depth, so the desk stands on the board from its
    # chain activity alone, with no provisioning act.
    source = SessionFilesSource(build_tree(tmp_path))
    workers = by_id(source.workers())
    assert workers[CHILD].sub_contact == ROOT
    assert workers[GRANDCHILD].sub_contact == ROOT


def test_frontier_advances_and_rereads_are_incremental(tmp_path):
    root = build_tree(tmp_path)
    source = SessionFilesSource(root)
    source.workers()
    frontier = source.frontier()
    child_path = root / f"agent-{CHILD}" / "sessions" / f"{CHILD}.jsonl"
    assert frontier[CHILD]["offset"] == child_path.stat().st_size
    assert frontier[CHILD]["last_seq"] == 6
    with child_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(item(7, T0 + 240, {"type": "message", "role": "assistant",
                                               "text": "more"})) + "\n")
    workers = by_id(source.workers())
    assert workers[CHILD].last_heartbeat == T0 + 240
    assert source.frontier()[CHILD]["last_seq"] == 7


def test_missing_root_reads_as_no_workers(tmp_path):
    source = SessionFilesSource(tmp_path / "no-such-dir")
    assert source.workers() == []


# -- the label rule, at its edges ---------------------------------------

def test_label_rule_edges():
    assert derive_label("") == ""
    assert derive_label("TASK: Fix the parser, then ship it") == "Fix the parser"
    assert derive_label("# A heading brief\nbody follows") == "A heading brief"
    assert derive_label("Meet at 12:30 to review the plan, all of it") == \
        "Meet at 12:30 to review the plan"
    assert derive_label("One, two") == "One, two"  # no fitting boundary: whole
    assert derive_label("x" * 121 + " words here now") == ""  # over the cap: refused
