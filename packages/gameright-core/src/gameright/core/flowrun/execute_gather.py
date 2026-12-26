from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from ..flowcheck import (
    _declaration_path,
    _experiment,
    _language_homes,
    _refuse_experiment,
    language_ref,
    read_flow,
)
from ..found import _clip, _rel, _subset_scan_problem, parse_routes
from ..statuspacket import _iso
from .flow_runs_rel import FLOW_RUNS_REL, _RUN_ID_RE, _record_path, read_record
from .write_record import _gather_entry, _set_entry, _step_entry, _write_record, new_run_id
from .language_text import _refusal
from .run_agent import _run_agent
from .fail_step import _run_assembly


def execute_gather(
    root: Path,
    declaration: Path,
    *,
    task: str,
    run_id: str | None = None,
    moment: datetime | None = None,
    experiment: tuple | None = None,
    registry=None,
    packet_builder=None,
    agent_executor=None,
) -> tuple[str, list[str], dict, dict | None]:
    """(status, lines, fields, record): run the declared
    gather step once, under its selected arm, writing the
    run record. ``agent_executor`` is the agent arm's
    session seam: a callable taking the assignment (a dict
    naming the task, the language text and the artefact
    path) and doing the session's half — depositing the
    packet at the contracted path. The CLI's executor is
    the --packet deposit; the tests inject stubs."""
    moment = moment or datetime.now(timezone.utc)
    root = Path(root)
    shown = _clip(str(declaration), 160)
    found, detail = read_flow(declaration, root, moment, experiment)
    if found.status == "FAIL":
        return "FAIL", list(found.lines), dict(found.fields), None
    steps = {step["name"]: step for step in detail["steps"]}
    step = steps.get("gather")
    if step is None:
        return _refusal(
            [
                "flow gather refused — the declaration at "
                f"{shown} declares no step named 'gather', "
                "so there is no G step to run. The gather "
                "is the step that produces the packet: "
                "declare it in the shipped form (kind: "
                "harness, impl: assembly — or kind: agent "
                "with the gather language), or run the "
                "pipeline's steps by their own programmes."
            ],
            {"state": "unverified", "error": "no-gather-step",
             "declaration": shown},
        )
    plan_entry = next(
        entry for entry in detail["plan"] if entry["step"]["name"] == "gather"
    )
    if step["kind"] == "harness" and step["impl"] == "assembly":
        arm: str | None = "assembly"
    elif step["kind"] == "agent":
        arm = "agent"
    else:
        arm = None
    if arm is None and not plan_entry["skipped"]:
        form = (
            f"a harness step with impl {step['impl']!r}"
            if step["kind"] == "harness"
            else f"a {step['kind']} step"
        )
        return _refusal(
            [
                "flow gather refused — the gather step at "
                f"{shown} is declared as {form}, which is "
                "neither of the two core G implementations "
                "(the assembly arm: kind: harness, impl: "
                "assembly; the agent arm: kind: agent with "
                "the gather language). The declaration is "
                "coherent — flow check passes it — but the "
                "core ships no arm for that form, and a "
                "gather the harness cannot run is not run "
                "by invention."
            ],
            {"state": "unverified", "error": "no-g-arm",
             "declaration": shown},
        )
    if run_id is not None and not _RUN_ID_RE.match(run_id):
        return _refusal(
            [
                f"flow gather refused — run id {run_id!r} is "
                "not a plain name (letters, digits, dashes, "
                "dots, underscores, opening with a letter or "
                "digit): a run id names a directory under "
                f"{FLOW_RUNS_REL}, and nothing else."
            ],
            {"state": "unverified", "error": "bad-run-id"},
        )
    record: dict | None = None
    existing: dict | None = None
    if run_id is not None:
        record, problem = read_record(root, run_id)
        if problem:
            return _refusal(
                [f"flow gather refused — {problem}"],
                {"state": "unverified", "error": "record-unreadable",
                 "run": run_id},
            )
    if record is not None:
        if record.get("task") != task:
            return _refusal(
                [
                    f"flow gather refused — run {run_id} "
                    "stands for a different task than the one "
                    "named: a run is one task's run. Name the "
                    "run's task, or start a new run for this "
                    "one."
                ],
                {"state": "unverified", "error": "task-mismatch",
                 "run": run_id},
            )
        existing = _gather_entry(record)
        if existing is not None and existing["state"] != "awaiting":
            return _refusal(
                [
                    f"flow gather refused — run {run_id} "
                    f"already records its gather as "
                    f"{existing['state']}: a step in a "
                    "terminal state is not re-run under the "
                    "same run. Start a new run to gather again."
                ],
                {"state": "unverified", "error": "already-recorded",
                 "run": run_id},
            )
        if existing is not None and (
            arm != "agent" or existing.get("arm") != "agent"
        ):
            return _refusal(
                [
                    f"flow gather refused — run {run_id} "
                    "stands awaiting an agent gather, and "
                    "the declaration now selects arm "
                    f"{arm!r}: the run was prepared under "
                    "the arm it names. Complete it under "
                    "that arm, or start a new run."
                ],
                {"state": "unverified", "error": "arm-changed",
                 "run": run_id},
            )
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
    if plan_entry["skipped"]:
        detail_text = "the declaration disables the gather step"
        if step["why"]:
            detail_text += f" — why: {step['why']}"
        detail_text += (
            "; the packet stands as a recorded absence for "
            "the steps that need it"
        )
        _set_entry(record, _step_entry(step, arm, "skipped", moment, detail_text))
        problem = _write_record(root, record)
        if problem:
            return _refusal(
                [f"flow gather: FAIL — {problem}"],
                {"state": "failed", "error": "record-unwritable",
                 "run": run_id},
            )
        lines = [
            "flow gather: the gather step is SKIPPED in "
            f"the declaration at {shown} — it does not "
            f"run, and the skip stands in the run record "
            f"(run {run_id}, tree {root})",
            "  gather — SKIPPED (enabled: false)"
            + (f" — why: {step['why']}" if step["why"] else ""),
            f"record: {_rel(root, _record_path(root, run_id))} "
            "— the packet stands as a recorded absence for "
            "the steps that need it.",
        ]
        return "PASS", lines, {
            "state": "skipped", "run": run_id, "arm": arm,
            "declaration": shown,
        }, record
    if arm == "assembly":
        return _run_assembly(
            root, record, step, task, moment, registry, packet_builder
        )
    return _run_agent(
        root, record, step, task, moment, existing, agent_executor,
        list(steps.values()),
    )
