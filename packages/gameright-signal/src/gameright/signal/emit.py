"""The dispatch/finish wrapper (plan §3.3; issue #1018): the
shipped producer of the runtime adapter's emission log.

One act, run by a desk at the moment of movement — the same act
that dispatches a worker or closes one out appends one record,
in the adapter's contract shape, to the deployment's emissions
file (``emissions.jsonl`` beside the deployment's configuration,
or a file named outright):

    {"act": "started" | "finished",
     "worker": {the WorkerRecord the wrapper reports},
     "proof_ref": "the finish's proof (finished only)"}

The runtime adapter's emissions intake tails that file and
derives the event; the journal's dedupe on the derived key is
the backstop if a record is ever appended twice.

The worker's own viewer line is part of the act, as the
deployment form stated it under #951: required on both
acts, at most the envelope's limit, refused over it and never
trimmed — an emission without its line is incomplete, and the
refusal names what is missing or the count it carries.

The worker's GUIP phase (#1079) is the act's optional half:
stated with ``--phase`` where the worker knows the step it
stands in — the started states the step it takes the work up
in, a finished the step the work ended in — and refused in
plain words where the named step is not one of the loop's
four. An emission without one is complete as it stands; the
wrapper states nothing on a silent worker's behalf.

The worker's door (#1157, re-derived by #1229) is the act's
other optional half: a door of the carried map
(``design/routes.yaml``) — the door the work's address
resolves to — stated with ``--door`` by the dispatching
desk on both acts, as the door's name or as the
``door.job`` address the work was dispatched under. The
wrapper resolves the statement against the standing tree's
map (``doorresolve``): a statement that resolves rides the
record as the door alone; a statement a standing map does
not declare is refused in plain words and nothing is
written; where no map stands, the statement cannot
resolve, the emission lands carrying no door, and the
act's own lines say so. The name's form stands under the
envelope's grammar (``door_refusal``) before any of it.
An emission without one is complete as it stands; the
wrapper names no door on a silent desk's behalf.

The worker's read-only standing (#1453) is stated with
``--readonly`` on the started act where the dispatching
desk dispatches a read/measure/report-only worker: the
record carries the standing, the runtime adapter carries
it into the started event's refs, and the pool-staffing
comparison excludes the worker from its counted set. A
finished act states nothing — the class stands from the
start that stated it.

The flag acts (#1693) are the wrapper's other two: the
surface that sees a worker stopped by an execution-risk
flag emits ``flag-stopped`` in the act — the flag's
species (``--species``: review-checkpoint or approval),
the act the flag blocked (``--act-blocked``, in plain
words), and the tree the seat stood in (``--tree``) — and
the surface that clears the stop emits ``flag-cleared``
with the clearance's form (``--clearance``: author-word,
re-seat, or review-pass). The record's shape carries the
act's own moment beside the worker record:

    {"act": "flag-stopped" | "flag-cleared",
     "worker": {the WorkerRecord the wrapper reports},
     "flag": {the stop's species, act and tree, or the
              clearance's form},
     "at": the act's epoch moment}

No field of either record can carry the flag notice's
text or the flagged content: the form states that a flag
stood, what kind it was, and what it stopped — nothing it
was about. A flag act missing its form's fields is
refused in plain words and nothing is written, on the
standing acts' own terms.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from gameright.core.found import Found

from .doorresolve import resolve_stated_door
from .envelope import (
    FLAG_CLEARANCES,
    FLAG_SPECIES,
    LINE_WORD_LIMIT,
    PHASES,
    door_refusal,
    line_word_count,
)
from .sources import WorkerRecord

_ACTS = ("started", "finished", "flag-stopped", "flag-cleared")


def run_emit(args) -> Found:
    kind = str(getattr(args, "kind", "") or "")
    if kind not in _ACTS:
        return Found(
            lines=[f"name the act: started, finished, flag-stopped "
                   f"or flag-cleared (got {kind!r})"],
            status="FAIL", fields={"ok": False})
    worker_id = str(getattr(args, "worker", "") or "")
    if not worker_id:
        return Found(
            lines=["name the worker (--worker ID)"],
            status="FAIL", fields={"ok": False})
    line = str(getattr(args, "line", "") or "")
    if not line.strip():
        return Found(
            lines=["refused: this emission carries no viewer line — a wrapper "
                   "emission without its line is incomplete (#951). Write the "
                   "line in plain words (at most "
                   f"{LINE_WORD_LIMIT}) and emit again."],
            status="FAIL", fields={"ok": False, "reason": "no viewer line"})
    phase = str(getattr(args, "phase", "") or "")
    if phase and phase not in PHASES:
        return Found(
            lines=[f"refused: a worker's phase is one of "
                   f"{', '.join(PHASES)}; this one names {phase!r}. State "
                   "the step the work stands in, or state none."],
            status="FAIL", fields={"ok": False, "reason": "phase not stated", "phase": phase})
    door = str(getattr(args, "door", "") or "")
    door_note = ""
    if door:
        refusal = door_refusal(door)
        if refusal:
            return Found(
                lines=[f"refused: {refusal}."],
                status="FAIL", fields={"ok": False, "reason": "door refused", "door": door})
        stated = door
        door, refusal, door_note = resolve_stated_door(
            stated, str(getattr(args, "root", "") or ""))
        if refusal:
            return Found(
                lines=[f"refused: {refusal}."],
                status="FAIL", fields={"ok": False, "reason": "door unresolved", "door": stated})
    words = line_word_count(line)
    if words > LINE_WORD_LIMIT:
        return Found(
            lines=[f"refused: a viewer line is at most {LINE_WORD_LIMIT} words; "
                   f"this one carries {words}. Shorten it in your own words — "
                   "the line is never trimmed for you."],
            status="FAIL", fields={"ok": False, "reason": "line over limit", "words": words})

    flag: dict = {}
    if kind == "flag-stopped":
        species = str(getattr(args, "species", "") or "")
        if species not in FLAG_SPECIES:
            return Found(
                lines=[f"refused: a flag stop states the flag's species — "
                       f"one of {', '.join(FLAG_SPECIES)}; this one names "
                       f"{species!r}. The species is the whole of what the "
                       "record states about the flag — never its text."],
                status="FAIL", fields={"ok": False, "reason": "species not stated", "species": species})
        act_blocked = str(getattr(args, "act_blocked", "") or "")
        if not act_blocked.strip():
            return Found(
                lines=["refused: a flag stop names the act the flag blocked "
                       "(--act-blocked), in plain words — the read, the push, "
                       "the install it stopped. A stop that does not say "
                       "what it stopped is the silence this act exists to end."],
                status="FAIL", fields={"ok": False, "reason": "act not stated"})
        tree = str(getattr(args, "tree", "") or "")
        if not tree.strip():
            return Found(
                lines=["refused: a flag stop names the tree the seat stood "
                       "in (--tree) — a stop with no tree cannot be found "
                       "again to be cleared."],
                status="FAIL", fields={"ok": False, "reason": "tree not stated"})
        flag = {"species": species, "act_blocked": act_blocked, "tree": tree}
    elif kind == "flag-cleared":
        clearance = str(getattr(args, "clearance", "") or "")
        if clearance not in FLAG_CLEARANCES:
            return Found(
                lines=[f"refused: a clearance states its form — one of "
                       f"{', '.join(FLAG_CLEARANCES)}; this one names "
                       f"{clearance!r}. A stop closes only on a clearance "
                       "the record holds."],
                status="FAIL", fields={"ok": False, "reason": "clearance not stated", "clearance": clearance})
        flag = {"clearance": clearance}

    path = getattr(args, "file", None)
    deployment = getattr(args, "deployment", None)
    if not path and deployment:
        path = str(Path(deployment) / "emissions.jsonl")
    if not path:
        return Found(
            lines=["name the emissions file (--file PATH or --deployment DIR)"],
            status="FAIL", fields={"ok": False})

    now = time.time()
    started_at = float(getattr(args, "started_at", 0.0) or now)
    finished_at = None
    if kind == "finished":
        finished_at = float(getattr(args, "finished_at", 0.0) or now)
    worker = WorkerRecord(
        worker_id=worker_id,
        sub_contact=str(getattr(args, "desk", "") or ""),
        issue_ref=str(getattr(args, "issue", "") or ""),
        state="finished" if kind == "finished" else "running",
        started_at=started_at,
        last_heartbeat=started_at,
        finished_at=finished_at,
        line=line,
        label=str(getattr(args, "label", "") or "") if kind == "started" else "",
        phase=phase,
        door=door,
        parent=str(getattr(args, "parent", "") or ""),
        readonly=bool(getattr(args, "readonly", False)) if kind == "started" else False,
    )
    record = {"act": kind, "worker": worker.record_dict(),
              "proof_ref": str(getattr(args, "proof", "") or "") if kind == "finished" else ""}
    if kind in ("flag-stopped", "flag-cleared"):
        record["flag"] = flag
        record["at"] = now
    target = Path(path)
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    lines = [f"emitted {kind}: {worker_id} ({worker.issue_ref}) -> {target}"]
    if door_note:
        lines.append(door_note)
    return Found(
        lines=lines,
        status="PASS", fields={"ok": True, "kind": kind, "worker": worker_id,
                                "file": str(target), "door": door},
    )
