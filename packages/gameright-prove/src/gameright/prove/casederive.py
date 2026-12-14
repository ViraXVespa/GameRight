"""prove case derivation — the cases a tree's registries
already name (issue #545, slice S4).

The design's derivation rule (DD's lesson, design §4): most
cases should not be hand-declared — where a tree carries a
registry of things, cases derive from it, and the
declaration carries only what derivation cannot know:
overrides and skips. The first registry is the shot flows
on disk: every flow file under the flow dir (the shot
toolset's own enumeration — every ``*.json`` but the states
file) derives one case, ``shot-<flow>``, judged by shot
over that flow and routed on the flow's own definition
file, so a flow edit routes its case and — the flow file
being a shot case's standing input — stales its verdict.
The identity's hyphen form is the grammar's constraint,
not a taste: DD's ``kind:name`` shape (design §1) cannot
be written as a key in the routes-subset grammar — its
parser partitions a line on the first colon — so a
derived identity a declaration could never spell could
never be overridden, and derivation spells its identities
in the form the declaration can carry.

A derived case covers no code-map area: which area a flow
belongs to is exactly what derivation cannot know, so the
case earns no area credit until a declaration says so. Its
fingerprint, its judging and its ledger discipline are the
declared cases' own (``caseledger``, ``caserunner``); its
provenance rides along as the case's ``origin`` and is
named wherever the universe renders — the listing, the
coverage read, the ledger row.

Composition is by identity: ``case_universe`` is the one
seam every case surface reads through (the listing, the
coverage read, the umbrella's selection, ``--case``). A
declared case whose identity a derived case would carry
replaces the derived one wholesale — the declaration IS
the case: its covers, its route, its classes, or its
``skip:`` with the reason, which is how a tree skips a
derived case. A declared case naming the same flow under
a different identity is the tree's own addition, not an
override: both stand, and the listing's DERIVED mark keeps
that visible rather than silent.

Derivation reads file existence only — never the flow's
contents. A flow file that cannot run still derives its
case: at run time the adapter answers UNRUNNABLE with the
reason (the S3 discipline), so a broken flow stands in the
universe as a broken case, never as an absence.
"""
from __future__ import annotations

from pathlib import Path

from .caseledger import SHOT_FLOW_DIR
from .cases import Case, prove_cases


def derive_cases(root: Path) -> list[Case]:
    """The cases the tree's on-disk registries derive, in
    registry order (flow files sorted by name). Empty when
    the tree carries no registry derivation can read."""
    folder = root / SHOT_FLOW_DIR
    if not folder.is_dir():
        return []
    derived: list[Case] = []
    for path in sorted(folder.glob("*.json")):
        if path.name == "states.json" or not path.is_file():
            continue
        stem = path.stem
        derived.append(
            Case(
                id=f"shot-{stem}",
                covers=(),
                when=(f"{SHOT_FLOW_DIR}/{path.name}",),
                when_status=(),
                run="",
                run_kind="shot",
                judge="shot",
                expect_present=(),
                expect_absent=(),
                flow=stem,
                why="",
                classes=(),
                exclusive=False,
                enabled=True,
                skip="",
                origin="derived",
            )
        )
    return derived


def case_universe(
    root: Path,
) -> tuple[list[Case] | None, list[Case], str]:
    """(universe, declared, problem): the case universe —
    the declared cases ∪ the derived ones, declarations
    standing as overrides and skips by identity (see the
    module docstring). universe is None when the tree
    carries neither a declaration nor anything derivation
    can read — the reads then say so plainly, as they did
    before derivation existed. declared is the declaration
    alone ([] when there is none), so a caller can say
    which half of the universe it is showing. A present but
    unusable declaration is a problem, as everywhere in
    this family: derivation never papers over a declaration
    the tree made and the reader cannot use."""
    declared, problem = prove_cases(root)
    if problem:
        return None, [], problem
    derived = derive_cases(root)
    if declared is None and not derived:
        return None, [], ""
    declared = declared or []
    overridden = {case.id for case in declared}
    universe = declared + [
        case for case in derived if case.id not in overridden
    ]
    return universe, declared, ""
