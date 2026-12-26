"""The runnable Understand and Implement steps (issue #552, S4).

S3 made the first step run: ``gameright flow gather``
executes the gather under its two core arms and writes the
run record — the seam this slice stands on. The design
(§3) names Understand and Implement **agent steps**: U
consumes the task and the gather's packet and produces the
``approach`` artefact; I consumes the task and the approach
and produces the ``diff`` artefact. This slice makes both
run, under the same harness-side contract the gather's
agent arm proved:

- the step's language (resolved from the store, variant
  selection by declaration or experiment descriptor
  standing) is its execution surface;
- a first invocation writes the run record with the step
  *awaiting* — the assignment standing in the record: the
  task, the step's language text, its inputs (each input
  artefact's state and, where it stands, its path) and the
  produced artefact's contracted path;
- a completing invocation (``--approach FILE`` /
  ``--diff FILE``, or an injected executor in the tests)
  deposits the session's artefact, which the runner
  validates against the contract — a produced artefact
  stands at the path, non-empty — and seals into the
  record with its digest;
- a session that deposits nothing records a *failed* step
  — never a fabricated artefact, never a silent pass.

**Inputs are resolved from the record, by the plan.** The
check's plan names each need's source — a seed, an earlier
step, or a recorded none — and the runner honours exactly
that: a context artefact whose producer stands *done* in
the record is consumed from its sealed path; a producer
the declaration disables gives the recorded absence the
design's none-tolerances name (understand takes ``packet``
as none with gather off; implement takes ``approach`` as
none with understand off — and then, per the implement
language, the task and the packet are the whole brief, so
the packet is resolved as the brief's other half under the
same rules). A producer still *awaiting*, a producer
*failed*, or a producer that has not run in this run at
all refuses the invocation in plain words, naming the
remedy: the step's input does not stand, and the runner
does not invent it. An input artefact the record seals but
the tree no longer holds is a failed step, named — the
record and the tree disagree, and the run cannot proceed
on a vanished input.

A disabled step is recorded as skipped, with its why —
the recorded absence the steps that need it consume. A
step in a terminal state is not re-run under the same run;
an awaiting step is the one continuable state, and it
completes under the language it was assigned — a variant
changed since the assignment refuses, naming both.

Only agent steps run here: U and I are agent steps by the
design, and a declaration giving either another kind is
coherent for the check but has no runner in the core — the
refusal names the form, as the gather's does for its
unarmed forms. The Prove binding is S5; the benchmark
matrix is S6.

The one exception to the terminal-state rule is the
corrective re-entry (issue #611): when the run's prove
step stands done with a FAIL verdict over a diff that
stood, ``flow implement`` admits exactly one re-entry
— the implement step's attempt 2, under the same run —
with the correction its own act in the record, the
failed verdicts among the re-entered step's inputs,
and the bound structural (the record's corrections
list holds at most one entry). The first attempt's
entry is never rewritten; a second failure is terminal.

MCP classification: ``flow understand`` and
``flow implement`` are **write** — each executes a step
and writes the record; MCP refuses both.
"""
from __future__ import annotations
from .approach_name import (
    APPROACH_NAME,  # noqa: F401
    DIFF_NAME,  # noqa: F401
    STEP_SHAPES,  # noqa: F401
    _inputs_summary,  # noqa: F401
    _resolve_input,  # noqa: F401
)
from .deposit_executor import (
    flow_implement,  # noqa: F401
    flow_understand,  # noqa: F401
)
from .execute_step import execute_step  # noqa: F401
from .input_lines import _input_lines  # noqa: F401
