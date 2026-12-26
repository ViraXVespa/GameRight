"""The runnable Gather step (issue #552, S3): the two core G arms.

S1 declared the flow and S2 bound its language store; this
slice makes the first step *run*. ``gameright flow gather``
takes a checked declaration (the S1 read — a defective
declaration runs nothing), the run's task, and executes the
gather step under the arm the declaration — or an experiment
descriptor's ``arms:`` selection — names:

- **assembly** (``kind: harness, impl: assembly``): the
  deterministic packet. The design's named adaptation lives
  here: ``look context`` is keyword-keyed, the demo's packet
  was task-keyed, so the step *derives* its targets from the
  task first — the declared areas and routes the task names,
  in declaration order, capped — and assembles one
  look-context packet per target into the step's one packet
  artefact. The builder is gameright-look's, imported
  lazily: the look toolset is an optional install, never a
  hard dependency of core (the caseexec Godot rule), and an
  install without it records a failed step in plain words.
  Assembly is pure over (tree, task): the same tree and task
  assemble a byte-identical packet — no instant and no run
  id stand in the packet; those are the record's facts.
- **agent** (``kind: agent`` with the gather language): the
  frontier-agent gather. Its execution surface is the
  step's language plus this harness-side contract: the step
  consumes the task and the record, and it produces the
  packet artefact standing at the run's contracted path.
  The harness cannot spawn the session, so the arm runs as
  an assignment and a deposit: a first invocation writes
  the run record with the step *awaiting* — the assignment
  (the task, the step's language text, the artefact's path)
  standing in the record — and a completing invocation
  (``--packet FILE``, or an injected executor in the tests)
  deposits the session's packet, which the runner validates
  against the contract (a packet artefact stands at the
  path, non-empty) and seals into the record. A session
  that deposits nothing records a *failed* step — never a
  fabricated packet, never a silent pass.

The local gather-pick arm is not built (the design's
stretch item); the declaration's contract already admits
it, and an experiment naming it is refused by the read.

**The run record** is the seam S4's Understand/Implement
runners stand on. A run is a directory,
``flow-runs/<run-id>/`` at the tree's root, holding
``record.json``
(machine-written: the run's id, declaration, task, start
instant, and one entry per executed step — its arm, its
state, its artefacts with digests) and the steps' artefact
files (the gather's is ``packet.md``). The root, not
``design/``: the assembly arm's builder sweeps the tree's
design documents into the packet, so a record kept there
would feed the next run's assembly its own prior packet —
successive runs over one tree stay byte-identical because
the record stands outside every sweep the builder makes.
A run is continued
by naming its id: the record's task must match, a step in a
terminal state (done, failed, skipped) is not re-run under
the same run — a re-run is a new run — and an awaiting
agent gather is the one continuable state. A disabled
gather is recorded as skipped, with its why: the recorded
absence S1 designed, now in the run's own record.

**Attempts and the one re-entry (issue #611).** Every step
entry carries its ``attempt`` (1 for a step's first
execution). A step's *standing* entry is its
highest-attempt entry; earlier attempts stay in the record
closed and unmutated. Exactly one loop in the pipeline
spends a second attempt: the flow-prove language's
corrective edit — a prove step completed with a FAIL
verdict over the implement step's diff opens one
re-entry of implement (attempt 2, the failed verdicts as
its named input), and the re-entered implement re-runs
prove (attempt 2). The edit itself is recorded as its own
act in the record's top-level ``corrections`` list (at
most one entry — the bound is structural), and the
discipline's counting is a read over the records
(``count_corrections``), never a counter kept beside them.
The design stands on issue #611.

MCP classification: ``flow gather`` is **write** — it
executes a step and writes the record; MCP refuses it.
"""
from __future__ import annotations
from .execute_gather import execute_gather  # noqa: F401
from .flow_gather import flow_gather  # noqa: F401
from .flow_runs_rel import (
    FLOW_RUNS_REL,  # noqa: F401
    MAX_TARGETS,  # noqa: F401
    PACKET_NAME,  # noqa: F401
    RECORD_NAME,  # noqa: F401
    _RUN_ID_RE,  # noqa: F401
    _record_path,  # noqa: F401
    assemble_packet,  # noqa: F401
    derive_targets,  # noqa: F401
    read_record,  # noqa: F401
    run_dir,  # noqa: F401
)
from .language_text import _language_text  # noqa: F401
from .run_agent import _task  # noqa: F401
from .write_record import (
    _attempt_artefact_name,  # noqa: F401
    _attempt_of,  # noqa: F401
    _diff_change_set,  # noqa: F401
    _set_entry,  # noqa: F401
    _standing_entry,  # noqa: F401
    _step_entry,  # noqa: F401
    _write_record,  # noqa: F401
    count_corrections,  # noqa: F401
    new_run_id,  # noqa: F401
)
