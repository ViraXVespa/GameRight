from __future__ import annotations
from pathlib import Path
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from ..doclayout import tree_path
from .doc_1 import FLOW_REL
from .plan_lines import _plan_lines, _stops_lines, read_flow
from .parse_declaration import parse_experiment, parse_experiment_arms


def _declaration_path(ctx) -> tuple[Path | None, Path]:
    """(declaration, root) for a flow handler: the --config
    path named directly, else the tree's design/flow.yaml;
    (None, root) when no declaration stands anywhere."""
    root = _root(ctx)
    config_arg = str(getattr(ctx.args, "config", "") or "")
    if config_arg:
        return Path(config_arg).expanduser(), root
    declared = tree_path(root, FLOW_REL)
    if declared.is_file():
        return declared, root
    return None, root


def _experiment(ctx) -> tuple[str | None, dict | None, dict | None, list[str]]:
    """(shown, overrides, arms, problems) for the
    --experiment argument: (None, None, None, []) when no
    descriptor was named; otherwise the descriptor's path as
    shown, its parsed variant selections and arm selections,
    and any problems (why it selects nothing)."""
    arg = str(getattr(ctx.args, "experiment", "") or "")
    if not arg:
        return None, None, None, []
    path = Path(arg).expanduser()
    shown = _clip(str(path), 160)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return shown, None, None, [
            "the descriptor could not be read as UTF-8 text, "
            "so it selects nothing"
        ]
    overrides, problems = parse_experiment(text)
    arms, arm_problems = parse_experiment_arms(text)
    return shown, overrides, arms, problems + arm_problems


def _refuse_experiment(ctx, verb: str, shown: str, problems: list[str]):
    """Render a defective experiment descriptor's refusal:
    the descriptor is the defective input, so the read renders
    no verdict over the pipeline at all."""
    ctx.out.line(
        f"{verb} refused — the experiment descriptor at "
        f"{shown} is defective, and a defective descriptor "
        "selects nothing:"
    )
    ctx.out.extend(f"- {problem}" for problem in problems)
    return "FAIL", {
        "error": "defective-experiment", "state": "defective",
        "steps": 0, "enabled": 0, "skipped": 0, "project": 0,
        "experiment": shown,
    }


def flow_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow check``."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow check: no flow is declared for this tree — "
            "no --config named a declaration, and "
            f"{FLOW_REL} does not stand in {root}. The read "
            "renders no verdict over a pipeline it did not "
            f"read. Declare the tree's pipeline in {FLOW_REL}: "
            "one steps: entry per step, each with its kind "
            "and its needs/produces contract."
        )
        return "FAIL", {
            "error": "no-declaration", "state": "unverified",
            "steps": 0, "enabled": 0, "skipped": 0, "project": 0,
        }
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow check", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    found, _detail = read_flow(declaration, root, experiment=experiment)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def flow_steps(ctx) -> tuple[str, dict]:
    """Handler for ``gameright flow steps``: the pipeline as a
    rendered view — the same read as flow check, rendered as
    the steps themselves rather than a verdict."""
    declaration, root = _declaration_path(ctx)
    if declaration is None:
        ctx.out.line(
            "flow steps: no flow is declared for this tree — "
            f"{FLOW_REL} does not stand in {root} and no "
            "--config named one. There is no pipeline to render."
        )
        return "FAIL", {
            "error": "no-declaration", "state": "unverified",
            "steps": 0, "enabled": 0, "skipped": 0, "project": 0,
        }
    exp_shown, overrides, arms, exp_problems = _experiment(ctx)
    if exp_problems:
        return _refuse_experiment(ctx, "flow steps", exp_shown, exp_problems)
    experiment = (
        (exp_shown, overrides, arms) if exp_shown is not None else None
    )
    found, detail = read_flow(declaration, root, experiment=experiment)
    if found.status == "FAIL":
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    plan = detail["plan"]
    enabled = sum(1 for entry in plan if not entry["skipped"])
    lines = [
        f"flow steps — {len(plan)} declared, {enabled} enabled, "
        f"{len(plan) - enabled} skipped (declaration "
        f"{found.fields['declaration']}, tree {root}):",
        *_plan_lines(plan),
        *_stops_lines(detail.get("routes"), detail["steps"]),
        *detail["experiment"],
    ]
    ctx.out.extend(lines)
    return "INFO", dict(found.fields)
