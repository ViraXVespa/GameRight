"""prove — selection by address: the work standing at one door.job.

The second selector the umbrella carries (issue #1227),
beside the diff-driven selection in ``diffprove``: the
operator names an address — a ``door.job``, or a bare
``door`` for everything under it — and the checks and cases
whose verdicts carry that address run. The address is the
map's form, the one the skills state and ``gameright look
route`` resolves: it is read against the tree's own
design/routes.yaml, and an address the map does not carry
is refused in plain words before anything runs. The work
at the address is derived from the same join the verdict
lines stamp (doorjoin): a check stands at the address its
verdict carries, a case at the address its covers earn — so
the work a verdict names is the work the address runs, by
construction, not by a second table kept in step by hand.

No change set is read: the addressed checks judge the tree
as it stands (the diff-semantic detectors judge the working
tree, as they do under the umbrella with no range), and the
addressed cases run under the runner's discipline minus
the red-on-main probe, which belongs to a change set's
base. gd-load keeps its --gates switch on top of this
selector, exactly as it does over the ruleset's triggers:
the flag is the operator's say-so for a runtime gate, and
naming the gate's address selects it without switching it
on — an addressed gd-load a run cannot start for want of
--gates is named on the run's face, never silently dropped.

An address that resolves in the map but stands over no
prove work — a door's documentation job, say — runs
nothing and says so: the run is an INFO, never a vacuous
PASS. The ruleset still governs what it governs: an
unusable ruleset refuses the run, a failing check's line
carries its declared classes, and the size checks judge
under the bases the ruleset declares — the same verdicts
the umbrella would give the same work, by whichever
selector it was picked.
"""
from __future__ import annotations

import importlib
from pathlib import Path

from gameright.core.found import Found, _missing_root, read_routes, routes_jobs
from gameright.core.registry import Registry, load_registry

from .casederive import case_universe
from .caserunner import CaseOutcome, execute_cases, outcome_lines
from .catalogs import catalogs_check
from .conddeps import conditional_deps_check
from .contracts import contracts_check
from .doorjoin import (
    ROUTES_FILE,
    case_addresses,
    check_addresses,
    routes_jobs_by_door,
    routes_join,
)
from .diffsemantics import diff_claim, diff_drift, diff_stale
from .docssize import docs_size
from .filecap import file_cap
from .floorcheck import floor_check
from .wordban import word_ban
from .loadgraph import load_graph
from .ruleset import PROVE_CHECK_NAMES, PROVE_RULES_FILE, prove_ruleset
from .selftests import _negative_timeout, selftests_run


def _godot_tool(module_name: str, func_name: str):
    """Resolve one Godot-side prove check from the
    ``gameright.godot`` toolset, or None when that toolset
    is not installed — the lazy, optional reach diffprove
    and caseexec each carry in their own hand, so the Godot
    checks never become a hard dependency of this package."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _godot_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the Godot toolset (gameright-godot), which "
            "is not installed for this Python.",
            "The prove group's Godot-side checks live there; install "
            "it to run them from the prove umbrella.",
        ],
        fields={"gameright_godot": "missing"},
    )


def _refusal(address: str, lines: list[str], error: str) -> Found:
    return Found(
        lines=lines,
        status="FAIL",
        fields={"address": address, "checks": 0, "error": error},
    )


def prove_job(
    root: Path,
    address: str,
    *,
    registry: Registry | None = None,
    timeout: int = 120,
    gates: bool = False,
) -> Found:
    """Run the prove work standing at one address.

    ``address`` is a ``door.job`` from the tree's
    design/routes.yaml, or a bare ``door`` for every address
    under it. The checks whose verdicts carry the address
    run in the umbrella's standing order; the cases whose
    verdicts carry it run after them, live ones in universe
    order with exclusive cases last, the rest recorded
    skipped in the ledger like any run's."""
    from .jobrunrun import _ProveJobRun
    return _ProveJobRun(root, address, registry=registry, timeout=timeout, gates=gates).execute()
