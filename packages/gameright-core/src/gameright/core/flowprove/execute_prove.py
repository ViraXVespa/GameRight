from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..flowcheck import (
    _declaration_path,
    _experiment,
    _refuse_experiment,
    language_ref,
    read_flow,
)
from ..flowrun import (
    _RUN_ID_RE,
    _attempt_artefact_name,
    _attempt_of,
    _diff_change_set,
    _record_path,
    _set_entry,
    _standing_entry,
    _step_entry,
    _task,
    _write_record,
    new_run_id,
    read_record,
    run_dir,
)
from ..flowsteps import _input_lines, _inputs_summary, _resolve_input
from ..found import _clip, _git, _rel, git_stand_down
from ..statuspacket import (
    DEFAULT_REQUESTER,
    _iso,
    load_config,
    resolve_watch,
)
from .verdicts_name import PROVE_IMPLS, _fail_step, _refusal
from .run_prove import _run_prove
from .standing_attempt import _standing_attempt


def execute_prove(
    root: Path,
    declaration: Path,
    *,
    task: str,
    run_id: str | None = None,
    moment: datetime | None = None,
    experiment: tuple | None = None,
    registry=None,
    judge=None,
    timeout: int = 120,
    toolset: dict | None = None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): run the declared
    prove step once, writing the run record. ``judge`` and
    ``toolset`` are the test seams: the judging install the
    case runner stamps its rows with (derived from the
    install at run time when not given), and #545's
    machinery itself (imported lazily when not given)."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    shown = _clip(str(declaration), 160)
    found, detail = read_flow(declaration, root, moment, experiment)
    if found.status == "FAIL":
        return "FAIL", list(found.lines), dict(found.fields), None
    steps = detail["steps"]
    by_name = {step["name"]: step for step in steps}
    step = by_name.get("prove")
    if step is None:
        return _refusal(
            [
                "flow prove refused — the declaration at "
                f"{shown} declares no step named 'prove', "
                "so there is no P step to run. Declare it "
                "in the shipped form (kind: harness, impl: "
                "prove-cases — or the interim prove-umbrella "
                "— with its language, flow-prove in the "
                "bundled store), or run the pipeline's "
                "steps by their own programmes."
            ],
            {"state": "unverified", "error": "no-prove-step",
             "step": "prove", "declaration": shown},
        )
    plan_entry = next(
        entry for entry in detail["plan"] if entry["step"]["name"] == "prove"
    )
    if run_id is not None and not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                f"flow prove refused — run id {run_id!r} "
                "is not a plain name (letters, digits, "
                "dashes, dots, underscores, opening with a "
                "letter or digit): a run id names a "
                "directory under flow-runs/, and nothing else."
            ],
            {"state": "unverified", "error": "bad-run-id",
             "step": "prove"},
        )
    record: dict | None = None
    if run_id is not None:
        record, problem = read_record(root, run_id)
        if problem:
            return _refusal(
                [f"flow prove refused — {problem}"],
                {"state": "unverified", "error": "record-unreadable",
                 "step": "prove", "run": run_id},
            )
    attempt = 1
    _kind, _r0 = _standing_attempt(record, task, run_id, plan_entry, attempt)
    if _kind == "return":
        return _r0
    attempt = _r0
    if not plan_entry["skipped"] and (
        step["kind"] != "harness" or step["impl"] not in PROVE_IMPLS
    ):
        form = (
            f"a harness step with impl {step['impl']!r}"
            if step["kind"] == "harness"
            else f"a {step['kind']} step"
        )
        return _refusal(
            [
                "flow prove refused — the prove step at "
                f"{shown} is declared as {form}, which is "
                "not a form the binding runs (kind: "
                "harness, impl: prove-cases — the cases "
                "binding — or impl: prove-umbrella, its "
                "interim). The declaration is coherent — "
                "flow check passes it — but P's verdicts "
                "must come from the judging harness, and a "
                "prove the harness cannot run is not run "
                "by invention."
            ],
            {"state": "unverified", "error": "no-runner-for-form",
             "step": "prove", "declaration": shown},
        )
    inputs: dict = {}
    missing = ""
    if not plan_entry["skipped"]:
        sources = plan_entry["sources"]
        if "diff" not in step["needs"]:
            inputs["diff"] = ("not-owed", {})
        else:
            state, info, block = _resolve_input(
                root, record, "diff", sources.get("diff")
            )
            if block:
                return _refusal(
                    [f"flow prove refused — {block}"],
                    {"state": "unverified", "error": "input-not-standing",
                     "step": "prove", "run": run_id},
                )
            if state == "missing":
                missing = "diff"
            inputs["diff"] = (state, info)
    if record is None:
        run_id = run_id or new_run_id(root, moment)
        record = {
            "run": run_id,
            "declaration": shown,
            "tree": str(root),
            "task": task,
            "started": _iso(moment),
            "steps": [],
        }
    if missing:
        return _fail_step(
            root, record, step, moment,
            "the diff artefact the record seals for this "
            "step's input does not stand in the tree any "
            "more — the record and the tree disagree, and "
            "the step does not run on a vanished input",
            inputs, attempt=attempt,
        )
    if plan_entry["skipped"]:
        detail_text = "the declaration disables the prove step"
        if step["why"]:
            detail_text += f" — why: {step['why']}"
        detail_text += (
            "; the run ends unproved — a pipeline that ends "
            "at implement never reads as proved"
        )
        _set_entry(
            record,
            _step_entry(
                step, step["impl"], "skipped", moment, detail_text,
                attempt=attempt,
            ),
        )
        problem = _write_record(root, record)
        if problem:
            return _refusal(
                [f"flow prove: FAIL — {problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "step": "prove", "run": run_id},
            )
        lines = [
            "flow prove: the prove step is SKIPPED in the "
            f"declaration at {shown} — it does not run, "
            "and the skip stands in the run record "
            f"(run {run_id}, tree {root})",
            "  prove — SKIPPED (enabled: false)"
            + (f" — why: {step['why']}" if step["why"] else ""),
            f"record: {_rel(root, _record_path(root, run_id))} "
            "— the run ends unproved: its verdicts stand "
            "as a recorded absence, and nothing in the run "
            "reads as proved.",
        ]
        return "PASS", lines, {
            "state": "skipped", "run": run_id, "step": "prove",
            "declaration": shown,
        }, record
    return _run_prove(
        root, record, step, moment, inputs,
        registry=registry, judge=judge, timeout=timeout,
        toolset=toolset, attempt=attempt,
    )
