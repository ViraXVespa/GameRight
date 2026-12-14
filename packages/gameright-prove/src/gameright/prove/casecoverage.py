"""prove cases / prove coverage — the reads over a tree's
declared prove cases (issue #545, slices S1–S2).

``prove cases`` is the routing table as a view: every declared
case with its trigger, its judge and its areas, in declaration
order (which is run order). ``prove coverage`` counts the
declaration against the tree: per code-map area, the live and
skipped cases standing for it; the uncovered areas; the
unrouted cases; the judge kinds in use; and — since S2 — the
unproved cases, counted from the runner's verdict ledger
(``caseledger``): a live case is proved only while a PASS
verdict stands in the ledger over its current fingerprint,
so a case that never ran, whose inputs moved since its last
verdict (stale, named as such), or whose standing verdict is
a failure counts as unproved, with the reason on the read's
face.

Neither read runs a case. Of the design's four coverage
zeros, three are counted here (uncovered areas, unrouted
cases, unproved cases); the fourth — unreached shot states —
rides the shot cases (S3) and still renders as not-counted
on the verdict's face rather than as a zero not measured.
"""
from __future__ import annotations

import fnmatch
from pathlib import Path

from gameright.core.found import Found

from .caseledger import (
    case_fingerprint,
    latest_by_case,
    read_ledger,
    tree_files,
)
from .cases import (
    CODE_MAP_FILE,
    JUDGE_KINDS,
    PROVE_CASES_FILE,
    Case,
    cases_map_problem,
    code_map_vocabulary,
    prove_cases,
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


def _load(root: Path, noun: str) -> tuple[list[Case] | None, Found | None]:
    """(cases, refusal): the tree's validated declaration, or
    the Found that refuses / reports its absence. cases is
    None exactly when refusal is not."""
    cases, problem = prove_cases(root)
    if problem:
        return None, _unusable(noun, problem)
    if cases is None:
        return None, Found(
            lines=[
                f"this tree declares no prove cases ({PROVE_CASES_FILE})",
            ],
            status="INFO",
            fields={"cases": 0},
        )
    return cases, None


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
    """The routing table as a view: the declaration, rendered."""
    cases, refusal = _load(root, "prove cases")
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
    lines = [
        f"cases: {len(cases)} declared in {PROVE_CASES_FILE} "
        f"({live} live, {skipped} skipped, {disabled} disabled), "
        "in declaration order — declaration order is run order"
    ]
    for case in cases:
        line = (
            f"{case.id}: covers [{', '.join(case.covers)}] — "
            f"{_trigger_text(case)} — judge {case.judge} — {_run_text(case)}"
        )
        if case.state == "skipped":
            line += f" — SKIPPED: {case.skip}"
        elif case.state == "disabled":
            line += " — DISABLED"
        if case.why:
            line += f" — {case.why}"
        lines.append(line)
    if vocabulary is None:
        lines.append(
            f"no code map read ({CODE_MAP_FILE}): the covers "
            "names above are shown as declared, unchecked "
            "against a map"
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={"cases": len(cases), "live": live, "skipped": skipped, "disabled": disabled},
    )


def _unproved(
    root: Path, live_cases: list[Case], files: list[str]
) -> tuple[list[tuple[str, str]] | None, Found | None]:
    """(unproved, refusal): each live case that does not
    stand proved, with its reason — never run, stale (its
    fingerprint moved since its latest verdict), a standing
    failure or unrunnable over its current inputs, or a
    fingerprint that cannot be taken. A case stands proved
    only while its latest ledger verdict is a PASS over its
    current fingerprint. refusal is set when the ledger
    itself cannot be read: the read then judges nothing
    from it."""
    rows, problem = read_ledger(root)
    if problem:
        return None, Found(
            lines=[
                f"prove coverage: the verdict ledger could not "
                f"be read: {problem}",
                "Coverage is unverified: which cases stand "
                "proved is read from the ledger, and this "
                "ledger cannot be read.",
            ],
            status="FAIL",
            fields={"error": "prove-ledger-unusable"},
        )
    latest = latest_by_case(rows or [])
    unproved: list[tuple[str, str]] = []
    for case in live_cases:
        fingerprint, fp_problem = case_fingerprint(root, case, files)
        if fp_problem:
            unproved.append((case.id, f"its fingerprint cannot be taken: {fp_problem}"))
            continue
        row = latest.get(case.id)
        if row is None:
            unproved.append((case.id, "never run"))
        elif row.fingerprint != fingerprint:
            unproved.append(
                (case.id, "stale — its inputs moved since its last verdict")
            )
        elif row.verdict == "PASS":
            continue
        elif row.verdict == "FAIL":
            unproved.append(
                (case.id, "standing fail — its last run failed over these inputs")
            )
        elif row.verdict == "UNRUNNABLE":
            unproved.append((case.id, "unrunnable at its last run"))
        else:
            unproved.append((case.id, "its last run declared a skip"))
    return unproved, None


def _routed(case: Case, files: list[str]) -> bool:
    """A live case is routed when some route can fire for it:
    a status trigger (deletions and renames are not in the
    tree to match, so the trigger itself is the route), or a
    `when` pattern matching at least one file in the tree.
    `when: ["*"]` — the always class — matches every file, so
    it falls out of the same rule."""
    if case.when_status:
        return True
    return any(
        fnmatch.fnmatchcase(path, pattern)
        for path in files
        for pattern in case.when
    )


def prove_coverage(root: Path) -> Found:
    """The coverage read: the declaration counted against
    the tree, its code map and its verdict ledger. Counts
    only — nothing runs."""
    cases, refusal = _load(root, "prove coverage")
    if refusal is not None:
        if refusal.status == "INFO":
            refusal.lines.append(
                "Coverage is unverified: there is no declaration "
                "to count. A tree declares its prove cases in "
                "design/prove_cases.yaml."
            )
            refusal.fields = {"cases": 0, "unverified": "no-declaration"}
        return refusal
    assert cases is not None
    vocabulary, present = code_map_vocabulary(root)
    if vocabulary is None:
        why = (
            f"{CODE_MAP_FILE} carries no systems table a "
            "vocabulary can be read from"
            if present
            else f"this tree carries no code map ({CODE_MAP_FILE})"
        )
        return Found(
            lines=[
                f"coverage counts code-map areas, and {why}: "
                "there is no area universe to count the "
                f"{len(cases)} declared case(s) against.",
                "Coverage is unverified. Declare the tree's "
                "systems in design/code-map.md to make it "
                "countable.",
            ],
            status="INFO",
            fields={"cases": len(cases), "areas": 0, "unverified": "no-code-map"},
        )
    problem = cases_map_problem(cases, vocabulary)
    if problem:
        return _unusable("prove coverage", problem)
    files = tree_files(root)
    live, skipped, disabled = _counts(cases)
    live_cases = [case for case in cases if case.state == "live"]
    unrouted = [case.id for case in live_cases if not _routed(case, files)]
    per_area: dict[str, tuple[int, int, int]] = {}
    uncovered: list[str] = []
    for slug in vocabulary:
        area_live = sum(1 for case in live_cases if slug in case.covers)
        area_skipped = sum(
            1 for case in cases if case.state == "skipped" and slug in case.covers
        )
        area_disabled = sum(
            1 for case in cases if case.state == "disabled" and slug in case.covers
        )
        per_area[slug] = (area_live, area_skipped, area_disabled)
        if area_live == 0:
            uncovered.append(slug)
    spread = {kind: 0 for kind in JUDGE_KINDS}
    for case in live_cases:
        spread[case.judge] += 1
    lines = [
        f"coverage: {len(cases)} cases declared ({live} live, "
        f"{skipped} skipped, {disabled} disabled) over "
        f"{len(vocabulary)} code-map areas"
    ]
    for slug in vocabulary:
        area_live, area_skipped, area_disabled = per_area[slug]
        line = (
            f"{slug}: {area_live} live, {area_skipped} skipped, "
            f"{area_disabled} disabled"
        )
        if area_live == 0:
            line += " — UNCOVERED"
        lines.append(line)
    lines.append(
        "uncovered areas: " + (", ".join(uncovered) if uncovered else "none")
    )
    if unrouted:
        lines.append(
            "unrouted cases: "
            + ", ".join(
                f"{case_id} (no route can fire for it in this tree)"
                for case_id in unrouted
            )
        )
    else:
        lines.append("unrouted cases: none")
    skipped_cases = [case for case in cases if case.state == "skipped"]
    if skipped_cases:
        lines.append(
            "skipped cases: "
            + "; ".join(f"{case.id} — {case.skip}" for case in skipped_cases)
        )
    lines.append(
        "judges in use (live cases): "
        + ", ".join(f"{kind}={spread[kind]}" for kind in JUDGE_KINDS if spread[kind])
        if live_cases
        else "judges in use (live cases): none — no live cases"
    )
    if live_cases and set(case.judge for case in live_cases) == {"exit"}:
        lines.append(
            "every live case is judged by exit code alone: no "
            "evidence-grade judging (result, expect or shot) "
            "is in use — reported, not failed"
        )
    unproved, refusal = _unproved(root, live_cases, files)
    if refusal is not None:
        return refusal
    assert unproved is not None
    lines.append(f"unproved cases: {len(unproved)}")
    if unproved:
        lines.append(
            "unproved: "
            + "; ".join(f"{case_id} ({reason})" for case_id, reason in unproved)
        )
    lines.append(
        "shot states: not counted — shot-flow cases land in "
        "programme slice S3"
    )
    gaps = len(uncovered) + len(unrouted) + len(unproved)
    if gaps:
        lines.append(
            "full coverage is defined as four zeros — uncovered "
            "areas, unrouted cases, unproved cases, unreached "
            "shot states without a reason; the three this read "
            f"counts stand at {len(uncovered)}, {len(unrouted)} "
            f"and {len(unproved)}"
        )
    return Found(
        lines=lines,
        status="FAIL" if gaps else "PASS",
        fields={
            "cases": len(cases),
            "live": live,
            "skipped": skipped,
            "disabled": disabled,
            "areas": len(vocabulary),
            "uncovered": len(uncovered),
            "unrouted": len(unrouted),
            "unproved": len(unproved),
            "shot_states": "not-counted",
        },
    )
