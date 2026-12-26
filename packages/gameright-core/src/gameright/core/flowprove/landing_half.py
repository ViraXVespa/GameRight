from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..found import _clip, _git, _rel, git_stand_down
from ..statuslanding import LANDING_REL, run_landing_check
from .verdicts_name import _coverage_state, _fail_step
from .finish import _finish
from .run_cases import _landing_declaration


def _landing_half(root: Path, moment: datetime) -> dict:
    """The interim binding's landing half over this tree:
    {state, result, lines, record} — the gate's own run,
    whole, when a declaration stands; the named absence
    when none does. ``result`` is the gate's RESULT word
    (PASS / FAIL) or None when no gate ran; ``record`` is
    what stands in the step's record entry under
    ``landing``. The halves compose in _run_umbrella,
    never in here. A declaration the gate cannot read or
    run (a malformed declaration, an unrunnable entry, a
    configured path that does not stand) comes back in
    the gate's own states with its FAIL: the half that
    did not pass is never dressed as one."""
    declared, problems = _landing_declaration(root)
    if problems:
        return {
            "state": "unreadable",
            "result": "FAIL",
            "lines": [
                "the landing check at the finish: NOT "
                "RUN — design/status.yaml could not be "
                "read, so no landing declaration could "
                "be resolved:",
                *(f"  {problem}" for problem in problems),
                "the landing half stands unreadable — "
                "not passed, and not absent: the config "
                "a declaration's path may live in did "
                "not read.",
            ],
            "record": {"state": "unreadable", "result": "FAIL"},
        }
    if declared is None:
        return {
            "state": "absent",
            "result": None,
            "lines": [
                "the landing check at the finish: none — "
                "the tree declares no landing checks (no "
                "landing: path in design/status.yaml, and "
                f"{LANDING_REL} does not stand in the "
                "tree), so the interim binding's finish "
                "is the umbrella alone; no landing "
                "verdict stands, and none is dressed as "
                "a pass"
            ],
            "record": {"state": "absent"},
        }
    found, _detail = run_landing_check(declared, root, now=moment)
    fields = found.fields
    return {
        "state": fields["state"],
        "result": found.status,
        "lines": [
            "the landing check at the finish (the gate's "
            "own face, over the tree's declared checks):",
            *found.lines,
        ],
        "record": {
            "state": fields["state"],
            "result": found.status,
            "checks": fields["checks"],
            "passed": fields["passed"],
            "missed": fields["missed"],
            "unrunnable": fields["unrunnable"],
            "config": fields["config"],
        },
    }


def _run_umbrella(
    root: Path,
    record: dict,
    step: dict,
    moment: datetime,
    inputs: dict,
    tools: dict,
    *,
    registry,
    timeout: int,
    attempt: int = 1,
) -> tuple[str, list[str], dict, dict]:
    code, _out, _err = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return _fail_step(
            root, record, step, moment,
            "the interim binding's umbrella reads its "
            "change set from git, and this tree is not a "
            "git working tree — no checks were run and no "
            "verdicts stand",
            inputs, attempt=attempt,
        )
    found = tools["prove_diff"](root, registry=registry, timeout=timeout)
    fields = found.fields
    if fields.get("error"):
        return _fail_step(
            root, record, step, moment,
            "the interim binding's umbrella refused: "
            + "; ".join(found.lines[:2])
            + " — no checks were run and no verdicts stand",
            inputs, attempt=attempt,
        )
    outcome = (
        "PASS" if found.status == "PASS"
        else "FAIL" if found.status == "FAIL"
        else "UNPROVED"
    )
    umbrella_outcome = outcome
    landing = _landing_half(root, moment)
    if landing["result"] == "FAIL":
        outcome = "FAIL"
    case_lines = [
        "the umbrella's own face (its checks and its "
        "cases, over the working tree):",
        *found.lines,
        "",
        *landing["lines"],
    ]
    coverage_line, zeros = _coverage_state(tools, root)
    failed_classes = list(fields.get("failed_classes") or [])
    extra_lines = [
        "  binding note: prove-umbrella is the interim "
        "binding — #545's runner has landed, and a "
        "declaration naming prove-cases binds to it "
        "directly"
    ]
    if landing["state"] == "absent":
        detail_suffix = (
            "; the landing check at the finish: none "
            "declared — the finish ran the umbrella alone"
        )
    else:
        detail_suffix = (
            f"; the landing check at the finish: "
            f"{landing['result']} (state {landing['state']})"
        )
        if landing["result"] == "FAIL":
            if umbrella_outcome == "FAIL":
                named = (
                    "both halves failed the step: the "
                    "umbrella's verdict and the landing "
                    "check's verdict each stand FAIL above"
                )
            else:
                named = (
                    "the landing half failed the step: "
                    f"the umbrella stands {umbrella_outcome}, "
                    "and the step's verdict composes both "
                    "halves"
                )
            extra_lines.append(f"  {named}")
            detail_suffix += f" — {named.split(':')[0]}"
    status, lines, out_fields, record = _finish(
        root, record, step, moment, inputs,
        binding="prove-umbrella",
        change_line=(
            "change: the working tree's change set, as "
            "the umbrella itself selects over it (the "
            "interim binding reads no diff artefact)"
        ),
        case_lines=case_lines,
        coverage_line=coverage_line, zeros=zeros,
        outcome=outcome,
        counts={
            "run": int(fields.get("cases_run", 0)),
            "skipped": int(fields.get("cases_skipped", 0)),
            "cases": int(fields.get("cases", 0)),
        },
        failed_classes=failed_classes,
        extra_lines=extra_lines,
        extra_fields={"landing": landing["record"]},
        detail_suffix=detail_suffix,
        attempt=attempt,
    )
    out_fields["landing_state"] = landing["state"]
    if landing["result"]:
        out_fields["landing_result"] = landing["result"]
    return status, lines, out_fields, record
