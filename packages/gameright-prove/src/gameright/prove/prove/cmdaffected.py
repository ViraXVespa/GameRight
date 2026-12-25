from __future__ import annotations
from gameright.core.found import Found, _root, git_stand_down
from ..casecoverage import (
    cases_listing,
    prove_coverage,
)
from ..diffprove import (
    _godot_tool,
    _godot_missing,
    _changed_paths,
    prove_diff,
)
from ..captioncorr import caption_correspondence
from ..affectedrun import affected, changed_files, render_ci_workflow
from ..triage import surface_commands
from ..triagereport import triage_report
from .allowance import _emit


def triage_cmd(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    umbrella = prove_diff(
        root,
        range_spec=getattr(ctx.args, "range", None),
        timeout=int(getattr(ctx.args, "timeout", 120) or 120),
        registry=ctx.registry,
        gates=bool(getattr(ctx.args, "gates", False)),
    )
    running = {(c.group, c.name) for c in ctx.registry.commands()}
    return _emit(ctx, triage_report(umbrella, surface_commands(root), running))


def cases_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, cases_listing(_root(ctx)))


def coverage_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, prove_coverage(_root(ctx)))


def classify_cmd(ctx) -> tuple[str, dict]:
    down = git_stand_down(
        _root(ctx), "The CI classify derivation",
        "the derivation of the change set from the tree's "
        "revisions — there is no git history to derive it "
        "from",
    )
    if down is not None:
        return _emit(ctx, down)
    from ..ciclassify import classify_found

    return _emit(
        ctx,
        classify_found(
            _root(ctx),
            event=getattr(ctx.args, "event", None) or None,
            base_ref=getattr(ctx.args, "base", None) or None,
            files_arg=getattr(ctx.args, "files", None) or None,
        ),
    )


def affected_cmd(ctx) -> tuple[str, dict]:
    down = git_stand_down(
        _root(ctx), "The affected-tests selection",
        "the derivation of the change set from the tree's "
        "revisions — there is no git history to derive it "
        "from",
    )
    if down is not None:
        return _emit(ctx, down)
    return _emit(
        ctx,
        affected(
            _root(ctx),
            base=getattr(ctx.args, "base", None) or None,
            files_arg=getattr(ctx.args, "files", None) or None,
            pr=bool(getattr(ctx.args, "pr", False)),
            all_tests=bool(getattr(ctx.args, "all", False)),
            run=bool(getattr(ctx.args, "run", False)),
            guard=getattr(ctx.args, "guard", None) or None,
            guards=bool(getattr(ctx.args, "guards", False)),
            e2e=bool(getattr(ctx.args, "e2e_needed", False)),
            emit_ci=getattr(ctx.args, "emit_ci", None) or None,
            suites_out=getattr(ctx.args, "suites_out", None) or None,
            misses=bool(getattr(ctx.args, "misses", False)),
            failed_suites=getattr(ctx.args, "failed_suites", None) or None,
            misses_out=getattr(ctx.args, "misses_out", None) or None,
        ),
    )


def caption_correspondence_cmd(ctx) -> tuple[str, dict]:
    from pathlib import Path

    return _emit(
        ctx,
        caption_correspondence(
            Path(ctx.args.artefact),
            Path(ctx.args.card_texts),
            card_attr=getattr(ctx.args, "card_attr", None) or "data-card",
            population=bool(getattr(ctx.args, "population", False)),
        ),
    )
