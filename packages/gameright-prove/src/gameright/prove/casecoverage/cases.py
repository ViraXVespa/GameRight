from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from ..casederive import case_universe
from ..caseledger import (
    SHOT_FLOW_DIR,
    case_fingerprint,
    latest_by_case,
    read_ledger,
    tree_files,
)
from ..cases import (
    CODE_MAP_FILE,
    JUDGE_KINDS,
    PROVE_CASES_FILE,
    Case,
    cases_map_problem,
    code_map_vocabulary,
)


def _unusable(noun: str, problem: str) -> Found:
    return Found(
        lines=[
            f"{noun}: the tree's prove cases could not be used: {problem}",
            "Fix the declaration (or remove it) before this read "
            "can judge it. Nothing was read from it.",
        ],
        status="FAIL",
        fields={"error": "prove-cases-unusable"},
    )


def _load(
    root: Path, noun: str
) -> tuple[list[Case] | None, list[Case], Found | None]:
    """(universe, declared, refusal): the tree's case
    universe — its validated declaration plus the cases
    derivation reads off its registries — or the Found that
    refuses / reports the universe's absence. universe is
    None exactly when refusal is not."""
    universe, declared, problem = case_universe(root)
    if problem:
        return None, [], _unusable(noun, problem)
    if universe is None:
        return None, [], Found(
            lines=[
                f"this tree declares no prove cases ({PROVE_CASES_FILE})",
            ],
            status="INFO",
            fields={"cases": 0},
        )
    return universe, declared, None


def _map_gate(
    root: Path, noun: str, cases: list[Case]
) -> tuple[list[str] | None, Found | None]:
    """(vocabulary, refusal): the code-map areas, with the
    covers cross-check applied when a vocabulary can be read.
    A tree with no readable map gets (None, None): the reads
    show the declaration as declared and say the map was not
    there to judge it against."""
    vocabulary, present = code_map_vocabulary(root)
    if vocabulary is None:
        return None, None
    problem = cases_map_problem(cases, vocabulary)
    if problem:
        return None, _unusable(noun, problem)
    return vocabulary, None


def _counts(cases: list[Case]) -> tuple[int, int, int]:
    live = sum(1 for case in cases if case.state == "live")
    skipped = sum(1 for case in cases if case.state == "skipped")
    return live, skipped, len(cases) - live - skipped


def _trigger_text(case: Case) -> str:
    parts = []
    if case.when:
        parts.append("when " + ", ".join(case.when))
    if case.when_status:
        parts.append("on status " + ", ".join(case.when_status))
    return "; ".join(parts) if parts else "no route"


def _run_text(case: Case) -> str:
    if case.judge == "shot":
        return f"shot flow {case.flow}"
    if case.run_kind == "check":
        return f"check {case.run}"
    return f"command {case.run}"


def cases_listing(root: Path) -> Found:
    """The routing table as a view: the universe, rendered."""
    cases, declared, refusal = _load(root, "prove cases")
    if refusal is not None:
        if refusal.status == "INFO":
            refusal.lines.append(
                "There is no routing table to show: a tree "
                "declares its prove cases in design/prove_cases.yaml."
            )
        return refusal
    assert cases is not None
    vocabulary, refusal = _map_gate(root, "prove cases", cases)
    if refusal is not None:
        return refusal
    live, skipped, disabled = _counts(cases)
    derived = len(cases) - len(declared)
    if derived:
        header = (
            f"cases: {len(cases)} in the universe ({len(declared)} "
            f"declared in {PROVE_CASES_FILE}, {derived} derived "
            "from the shot flows on disk) "
            f"({live} live, {skipped} skipped, {disabled} disabled) — "
            "declared cases in declaration order, derived cases "
            "after them; that order is run order"
        )
    else:
        header = (
            f"cases: {len(cases)} declared in {PROVE_CASES_FILE} "
            f"({live} live, {skipped} skipped, {disabled} disabled), "
            "in declaration order — declaration order is run order"
        )
    lines = [header]
    for case in cases:
        line = (
            f"{case.id}: covers [{', '.join(case.covers)}] — "
            f"{_trigger_text(case)} — judge {case.judge} — {_run_text(case)}"
        )
        if case.state == "skipped":
            line += f" — SKIPPED: {case.skip}"
        elif case.state == "disabled":
            line += " — DISABLED"
        if case.origin == "derived":
            line += (
                f" — DERIVED from the shot flow on disk "
                f"({SHOT_FLOW_DIR}/{case.flow}.json): declare "
                f"{case.id} in {PROVE_CASES_FILE} to override "
                "it, or to skip it with a reason"
            )
        if case.why:
            line += f" — {case.why}"
        lines.append(line)
    if vocabulary is None:
        lines.append(
            f"no code map read ({CODE_MAP_FILE}): the covers "
            "names above are shown as declared, unchecked "
            "against a map"
        )
    fields = {
        "cases": len(cases), "live": live,
        "skipped": skipped, "disabled": disabled,
    }
    if derived:
        fields["derived"] = derived
    return Found(lines=lines, status="PASS", fields=fields)
