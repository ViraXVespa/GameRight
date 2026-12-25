from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from gameright.prove.baselines import SCRIPT_CAP_BASELINE, _load_cap_baseline, baseline_base_problems, change_baseline


def _script_cap_recorded(
    baseline: str | None,
    baseline_base: str | None,
    change_base: str | None,
    dupes,
    fields: dict,
    lines: list[str],
    over,
    own: list[Path],
    problem,
    root: Path,
    sliced: bool,
    stray: list[str],
):
    """Load the recorded baseline the verdict is judged against; a refusal comes back as the Found to return."""
    baseline_rel = SCRIPT_CAP_BASELINE if baseline is None else baseline
    if baseline_base is not None and not baseline_rel:
        return Found(
            lines=lines + [
                "--baseline-base judges the standing baseline "
                "against a git ref, but the baseline is disabled "
                "here (--baseline \"\"), so there is no baseline "
                "judgement for it to join. Drop one of the two. "
                "Nothing was judged."
            ],
            status="FAIL",
            fields={"error": "baseline-base-without-baseline"},
        )
    if baseline_base is not None and sliced:
        return Found(
            lines=lines + [
                "--baseline-base judges the whole standing "
                "baseline under the standing cap, and a --limit "
                "run judges under a different cap — the two do "
                "not join. Re-run without --limit. Nothing was "
                "judged."
            ],
            status="FAIL",
            fields={"error": "baseline-base-with-slice"},
        )
    recorded = None
    recorded_dupes = None
    change_claim_problems: list[str] = []
    if change_base is not None:
        (
            _change_state,
            recorded,
            recorded_dupes,
            _change_components,
            change_claim_problems,
            change_problem,
        ) = change_baseline(
            root, baseline_rel, change_base, dupes=True, components=False
        )
        if change_problem:
            return Found(
                lines=lines + [change_problem],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-baseline-unreadable",
                    "baseline": baseline_rel,
                    "change_base": change_base,
                },
            )
    elif baseline_rel and not sliced:
        # script-cap judges no component tier of its own; the
        # loader's component map is read and set aside — the
        # writers carry any standing component records forward
        # untouched (issue #748).
        recorded, recorded_dupes, _recorded_components, problem = (
            _load_cap_baseline(root, baseline_rel)
        )
        if problem:
            return Found(
                lines=[
                    f"script-cap: the size baseline could not be used: "
                    f"{problem}",
                    "Fix the baseline file or remove it; the standing "
                    "debt was not judged against it.",
                ],
                status="FAIL",
                fields={"error": "size-baseline-unreadable", "checked": len(own)},
            )
    if sliced and baseline_rel and (root / baseline_rel).is_file():
        lines.append(
            f"baseline: {baseline_rel} stands but was not consulted — "
            "a --limit run judges under a different cap, and the "
            "baseline records the standing debt under the declared cap"
        )
    base_problems: list[str] = []
    if baseline_base is not None:
        base_problems = baseline_base_problems(
            root, baseline_rel, baseline_base
        )
    if recorded is None:
        problems = (
            len(over) + len(dupes) + len(stray) + len(base_problems)
        )
        if base_problems:
            lines += base_problems
            fields = {**fields, "baseline_base_problems": len(base_problems)}
        if change_base is not None:
            fields = {**fields, "change_base": change_base}
        return Found(
            lines=lines,
            status="FAIL" if problems else "PASS",
            fields=fields,
        )
    return (base_problems, baseline_rel, change_claim_problems, fields, lines,
            recorded, recorded_dupes)

