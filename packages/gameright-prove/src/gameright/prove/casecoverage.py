"""prove cases / prove coverage — the reads over a tree's
prove cases (issue #545, slices S1–S4).

``prove cases`` is the routing table as a view: every case
in the universe with its trigger, its judge and its areas —
declared cases in declaration order, derived cases (slice
S4, ``casederive``) after them, marked DERIVED on the face
(that order is run order). ``prove coverage`` counts the
universe against the tree: per code-map area, the live and
skipped cases standing for it; the uncovered areas; the
unrouted cases; the judge kinds in use; the unproved cases,
counted from the runner's verdict ledger (``caseledger``): a
live case is proved only while a PASS verdict stands in the
ledger over its current fingerprint, so a case that never
ran, whose inputs moved since its last verdict (stale, named
as such), or whose standing verdict is a failure counts as
unproved, with the reason on the read's face — a standing
failure naming the failure classes its verdict carried, as
recorded on its ledger row; and — since
S3 — the shot states: the states the tree declares in its
shot-state sources, counted reached when a proved shot
case's flow stands for them, skipped when a reason is
recorded (the states file's ignore entry, or the covering
case's own skip), and unreached otherwise, named with the
file that declares them.

Neither read runs a case. All four of the design's coverage
zeros are counted here; the shot-state count reads through
the Godot shot toolset's adapter, reached lazily — a tree
whose shot states cannot be read for want of that toolset
gets an unverified verdict for that zero, never a zero it
did not measure.
"""
from __future__ import annotations

import fnmatch
import importlib
from pathlib import Path

from gameright.core.found import Found

from .casederive import case_universe
from .caseledger import (
    SHOT_FLOW_DIR,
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
            reason = "standing fail — its last run failed over these inputs"
            if row.classes:
                reason += f" (failure classes: {row.classes})"
            unproved.append((case.id, reason))
        elif row.verdict == "UNRUNNABLE":
            unproved.append((case.id, "unrunnable at its last run"))
        else:
            unproved.append((case.id, "its last run declared a skip"))
    return unproved, None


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
