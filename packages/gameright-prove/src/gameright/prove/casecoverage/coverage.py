from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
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
from .cases import _counts, _load, _unusable
from .count import _routed, _shot_state_count
from .unproved import _unproved


def prove_coverage(root: Path) -> Found:
    """The coverage read: the case universe counted against
    the tree, its code map and its verdict ledger. Counts
    only — nothing runs."""
    cases, declared, refusal = _load(root, "prove coverage")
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
                f"{len(cases)} case(s) in the universe against.",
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
    derived = len(cases) - len(declared)
    if derived:
        header = (
            f"coverage: {len(cases)} cases in the universe "
            f"({len(declared)} declared, {derived} derived) "
            f"({live} live, {skipped} skipped, {disabled} "
            f"disabled) over {len(vocabulary)} code-map areas"
        )
    else:
        header = (
            f"coverage: {len(cases)} cases declared ({live} live, "
            f"{skipped} skipped, {disabled} disabled) over "
            f"{len(vocabulary)} code-map areas"
        )
    lines = [header]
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
    proved_ids = {case.id for case in live_cases} - {
        case_id for case_id, _reason in unproved
    }
    shot = _shot_state_count(root, cases, proved_ids)
    if isinstance(shot, Found):
        return shot
    shot_lines, shot_fields, shot_unreached, shot_unverified = shot
    lines += shot_lines
    gaps = len(uncovered) + len(unrouted) + len(unproved) + shot_unreached
    if gaps:
        lines.append(
            "full coverage is defined as four zeros — uncovered "
            "areas, unrouted cases, unproved cases, unreached "
            "shot states without a reason; they stand at "
            f"{len(uncovered)}, {len(unrouted)}, {len(unproved)} "
            f"and {shot_unreached}"
        )
    fields = {
        "cases": len(cases),
        "live": live,
        "skipped": skipped,
        "disabled": disabled,
        "areas": len(vocabulary),
        "uncovered": len(uncovered),
        "unrouted": len(unrouted),
        "unproved": len(unproved),
        **shot_fields,
    }
    if derived:
        fields["derived"] = derived
    if gaps:
        status = "FAIL"
    elif shot_unverified:
        status = "INFO"
        fields["unverified"] = shot_unverified
    else:
        status = "PASS"
    return Found(lines=lines, status=status, fields=fields)
