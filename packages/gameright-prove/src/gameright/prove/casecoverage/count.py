from __future__ import annotations
import fnmatch
import importlib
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


def _shot_state_count(
    root: Path, cases: list[Case], proved_ids: set[str]
) -> tuple[list[str], dict, int, str] | Found:
    """(lines, fields, unreached, unverified) for the
    shot-state zero — or the refusal Found, when the tree's
    shot states are present but cannot be read.

    The universe is the states the tree declares in its
    shot-state sources, read through the godot-shot adapter
    (an optional install, reached lazily, like every Godot
    reach in this family). A state is reached when a proved
    live shot case's flow stands for it — proved in the
    ledger's sense, over the case's current fingerprint, the
    same standing the unproved count judges. A state is
    skipped when a reason is recorded for it: the states
    file's ignore entry, or a skipped shot case whose flow
    stands for it, carrying the case's own reason. Anything
    else is unreached and named — the fourth zero."""
    shot_cases = [case for case in cases if case.judge == "shot"]
    try:
        adapter = importlib.import_module("gameright.godot_shot.caserun")
    except ImportError:
        adapter = None
    if adapter is None:
        if not shot_cases and not (root / SHOT_FLOW_DIR / "states.json").exists():
            return (
                [
                    "shot states: none declared — this tree "
                    "carries no shot cases and no shot-state "
                    f"declaration ({SHOT_FLOW_DIR}/states.json), "
                    "so there are no declared states to reach"
                ],
                {"shot_states": 0, "shot_reached": 0,
                 "shot_skipped": 0, "shot_unreached": 0},
                0,
                "",
            )
        return (
            [
                "shot states: not counted — the Godot shot "
                "toolset (gameright-godot-shot) is not "
                "installed, so this tree's shot states cannot "
                "be read"
            ],
            {"shot_states": "unavailable"},
            0,
            "shot-toolset-missing",
        )
    universe, ignore, problem = adapter.state_universe(root)
    if problem:
        return Found(
            lines=[
                f"prove coverage: the tree's shot states "
                f"could not be read: {problem}",
                "Coverage is unverified: the shot states are "
                "read from the tree's shot-state declaration, "
                "and this one cannot be read.",
            ],
            status="FAIL",
            fields={"error": "shot-states-unusable"},
        )
    if universe is None:
        return (
            [
                "shot states: none declared — this tree "
                f"carries no shot-state declaration "
                f"({SHOT_FLOW_DIR}/states.json), so there are "
                "no declared states to reach"
            ],
            {"shot_states": 0, "shot_reached": 0,
             "shot_skipped": 0, "shot_unreached": 0},
            0,
            "",
        )
    cover: dict[str, set[str]] = {}
    unreadable: list[tuple[str, str]] = []
    for case in shot_cases:
        states, _declared, flow_problem = adapter.flow_cover(root, case.flow)
        if flow_problem:
            unreadable.append((case.id, flow_problem))
            cover[case.id] = set()
        else:
            cover[case.id] = set(states or [])
    reached: set[str] = set()
    for case in shot_cases:
        if case.state == "live" and case.id in proved_ids:
            reached |= cover[case.id] & set(universe)
    skipped: dict[str, str] = {}
    for state in sorted(universe):
        if state in reached:
            continue
        reason = ignore.get(state, "")
        if reason:
            skipped[state] = reason
    for case in shot_cases:
        if case.state != "skipped":
            continue
        for state in sorted(cover[case.id] & set(universe)):
            if state not in reached and state not in skipped:
                skipped[state] = case.skip
    unreached = sorted(
        state for state in universe
        if state not in reached and state not in skipped
    )
    lines = [
        f"shot states: {len(universe)} declared, {len(reached)} "
        f"reached, {len(skipped)} skipped with a reason, "
        f"{len(unreached)} unreached without a reason"
    ]
    if skipped:
        lines.append(
            "shot states skipped: "
            + "; ".join(f"{state} — {skipped[state]}" for state in sorted(skipped))
        )
    if unreached:
        lines.append(
            "unreached shot states: "
            + ", ".join(f"{state} (from {universe[state]})" for state in unreached)
        )
    if unreadable:
        lines.append(
            "shot cases whose flow could not be read: "
            + "; ".join(f"{case_id} ({prob})" for case_id, prob in unreadable)
        )
    fields = {
        "shot_states": len(universe),
        "shot_reached": len(reached),
        "shot_skipped": len(skipped),
        "shot_unreached": len(unreached),
    }
    return lines, fields, len(unreached), ""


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
