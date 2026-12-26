"""The runnable Prove step (issue #552, S5): the P binding.

S1 declared the step, S2 bound its language, S3–S4 made the
steps before it run. This slice makes the last step run:
``gameright flow prove`` executes the declared prove step
behind its contract, binding directly to #545's prove-cases
machinery — the interim binding the design named is
unnecessary, because #545's runner, verdict ledger and
derivation have all landed.

The design (§3) names P a **harness** step: its verdicts
come from the judging harness, so they stay comparable and
stamped — the agent's judgement inside P is limited to the
corrective edit its language names. That re-entry is built
(issue #611, in flowsteps and the run record): a prove
step completed with a FAIL verdict opens the run's one
corrective edit — an implement re-entry — and this binding
then runs its second attempt over the re-entered diff,
under the same binding and the same selection rule; a
second FAIL is terminal for the run. The binding itself
does not change for the loop. Two registered
implementations stand behind the contract, and the record
names which one ran (the flow-prove language's first
point):

- **prove-cases** — the cases binding. Selection is by the
  change, and the change is the run's own ``diff``
  artefact: the changed paths (and the deletion/rename
  statuses a path pattern cannot see) are read out of the
  patch the implement step sealed, the case universe
  (declared ∪ derived, #545 S4) is routed over them by the
  shipped ``plan_cases``, the selected cases run through
  the shipped ``execute_cases``, and every verdict lands
  in the tree's verdict ledger under the judging install's
  name. With the diff standing as a recorded none
  (implement off) — or with a declaration that names no
  diff among the step's needs — there is no change to
  select over, and the run is the design's baseline
  capture: every live case in the universe runs, the
  skipped and disabled recorded with their standing.
- **prove-umbrella** — the interim binding, kept because
  the declaration still admits it: the ``prove prove``
  umbrella over the tree's ruleset and cases, selected
  over the working tree the way the umbrella itself
  selects, its case verdicts landing in the same ledger
  — plus the landing check at the finish, the interim
  binding's second half (#552 §3; the half S5 carried as
  a named remainder, bound by issue #658): when the tree
  carries a landing declaration — resolved exactly as
  ``status landing-check`` resolves its own — the step
  runs that gate over the tree after the umbrella, and
  the step's verdict composes both halves: each half's
  RESULT stands on the record, and a FAIL in either
  fails the step with the failing half named. A tree
  with no landing declaration runs the umbrella alone,
  and the record names the absence plainly — no landing
  verdict is fabricated over a tree that declares
  nothing, and a declaration that cannot be read or
  cannot run stands as the landing half's FAIL, never
  its pass.

**The verdicts artefact is read back from the ledger.**
The step's product (``flow-runs/<run-id>/verdicts.md``)
does not transcribe the runner's in-memory outcomes: after
the run, the step reads the ledger and takes each run
case's latest row — the verdict, its failure classes, its
judge kind and the judging install's stamp — so the
record's outcome and the ledger's standing verdict are the
same fact read twice, never two copies that can drift.
Verdicts the runner could not record (no judging install
can be named, the ledger cannot be written) are not
verdicts: the step records a *failed* step naming the
problem, and no artefact is fabricated over them. The
artefact also carries the coverage read's four zeros
(uncovered areas, unrouted cases, unproved cases,
unreached shot states) taken after the run — the state
the run leaves the tree in — or the coverage read's own
plain statement when it cannot be read.

A tree with no prove setup is a completed step with an
honest outcome: the machinery reports no case universe,
the artefact records exactly that, and the outcome reads
**UNPROVED** — unproved is a verdict, not a crash, and a
run that selected nothing to judge reads UNPROVED the
same way. Cases failing or unrunnable read **FAIL** with
their failure classes; a run whose judged cases all stand
PASS (skips recorded beside them) reads **PASS**.

The step runs in one invocation — a harness step has no
session to await — and a prove attempt in a run's record
is terminal, as its neighbours' are: the one second
attempt is the corrective edit's rerun (#611), admitted
only when the sealed re-entered implement stands in the
record, and stated attempt 2 with its own verdicts
artefact (`verdicts.2.md`) beside attempt 1's. A disabled prove is
recorded as skipped with its why, and the finish reads
unproved on its face: a pipeline that ends at implement
never reads as proved.

The prove toolset is an optional install beside core (the
caseexec Godot rule): the binding imports it lazily, and
an install without it records a failed step in plain
words, never a traceback.

MCP classification: ``flow prove`` is **write** — it
executes a step, runs the tree's cases and writes the
record; MCP refuses it.
"""
from __future__ import annotations
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_artefact_name,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _set_entry,
    _standing_entry,
    _step_entry,
    _task,
    _write_record,
    new_run_id,
    read_record,
    run_dir,
)
from .execute_prove import execute_prove  # noqa: F401
from .flow_prove import flow_prove  # noqa: F401
from .verdicts_name import (
    PROVE_IMPLS,  # noqa: F401
    VERDICTS_NAME,  # noqa: F401
)
