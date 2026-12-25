"""prove case execution — one case, run and judged
(issue #545, slices S2–S3).

The per-case half of the runner (``caserunner`` holds the
selection, the ledger write and the surfaces): a case's
``run`` executes — a project command line without a shell,
in the tree root, stdin closed (the landing-check
discipline), or a registered prove check invoked by name
with the umbrella's own arguments — and the case's judge
kind reads the evidence: exit (the exit code, or a check's
status), result (the run's own RESULT line; a check's
status), expect (named lines present or absent in the
output). A run that cannot start is UNRUNNABLE, its own
verdict class — never a pass, never a silent skip — and a
check that answers INFO has declined to judge, which the
exit and result judges class the same way. A shot-judged
case (slice S3) runs its named flow through the Godot shot
toolset's case-runner adapter, reached lazily like the
Godot checks: the adapter renders the flow run's verdict
in the same classes, and the toolset's absence is an
UNRUNNABLE naming it, never a pass in silence.
"""
from __future__ import annotations
from .case import execute_case  # noqa: F401
from .run import CaseOutcome  # noqa: F401
