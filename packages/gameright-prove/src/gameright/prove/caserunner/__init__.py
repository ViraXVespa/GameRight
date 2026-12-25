"""prove case runner — selection, the ledger write, the
run surfaces (issue #545, slice S2).

Selection is the case's own route over the umbrella's
change set: a `when` pattern matching a changed path, or a
`when_status` trigger the change set carries (a deletion
or rename a path pattern cannot see). Since issue #747
selection has two more sources, the run discipline the
umbrella borrows from Atlas ADE's test stage: the reached
set — the cases the tree's code map reaches from the
change set (``casereach``: a changed path inside an area
a case covers selects the case beside its route) — and
the always class, a case whose route carries the bare
`*` pattern: it fires on every change set, the empty one
included, because a pattern matching everything a change
set could carry is a stated form, not a coincidence of
paths. Run order is
declaration order with `exclusive` cases serialized last
(the demo's Godot rule, generalized); per-case execution
and judging live in ``caseexec``. Every outcome — run,
skipped, unrunnable — is appended to the verdict ledger
(``caseledger``) under the judging install's name: the
runner refuses before anything runs when no judge can be
named, because a verdict that cannot name the install
that produced it is not a verdict (the judging-installs
gate, #515/#516). Skipped and disabled cases whose route
fires are recorded as SKIPPED with their reason, never
run; cases whose route does not fire are not in the run
and are not recorded.

The discipline's other half runs over the outcomes
(``_failure_discipline``): a failure is rerun once,
identically — the same case, the same fingerprint, the
same tree — and a pass on the rerun is recorded as the
outcome, marked flaky on its row: the case did not pass
clean, and the record says so rather than dressing the
rerun as a first-try pass. A failure that stands the
rerun is probed, where the caller supplies the change
set's base tree, against that base: a failure there too
is red on main, marked on its row and carried by the
run — the change did not make it, so the change is not
taxed with it — while the row's verdict stands FAIL,
because the case is red and the record does not pretend
otherwise.

``run_one_case`` is the `--case <id>` surface: one named
case, run alone whatever the change set selects — the
GUIP Verify discipline (cheapest check, one edit, one
rerun; #552's P step binds here).

Since slice S4 the runner works over the case universe
(``casederive.case_universe``): declared cases plus the
ones derivation reads off the tree's registries, under the
same selection, judging and ledger discipline — a derived
case's row names its origin, and a FAIL row records the
failure classes its verdict carried.
"""
from __future__ import annotations
from gameright.core.judge import Judge, judge_for
from ..caseexec import CaseOutcome, execute_case
from .case import run_one_case  # noqa: F401
from .cases import (
    execute_cases,  # noqa: F401
    outcome_lines,  # noqa: F401
)
from .discipline import (
    changed_statuses,  # noqa: F401
    plan_cases,  # noqa: F401
)
