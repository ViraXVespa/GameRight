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
