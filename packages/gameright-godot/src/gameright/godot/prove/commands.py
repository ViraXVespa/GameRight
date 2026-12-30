from __future__ import annotations
from gameright.core.found import (
    Found,
    _clip,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    stray_ok,
)
from gameright.prove.ruleset import gate_off, measured_not_blocking
from .files import SCRIPT_CAP_BYTES, _emit
from .allowance import _landing_ref, _raise_allowance
from .checks import dupes_check, extract_check, unused_check
from .script_cap import script_cap


def script_cap_cmd(ctx) -> tuple[str, dict]:
    limit = int(getattr(ctx.args, "limit", SCRIPT_CAP_BYTES) or SCRIPT_CAP_BYTES)
    save_baseline = getattr(ctx.args, "save_baseline", None) or None
    allowance, refused = _raise_allowance(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    landing_with, refused = _landing_ref(ctx, save_baseline)
    if refused is not None:
        return _emit(ctx, refused)
    if save_baseline and limit != SCRIPT_CAP_BYTES:
        return _emit(
            ctx,
            Found(
                lines=[
                    "--save-baseline does not take a --limit override: "
                    "the baseline records the whole standing debt under "
                    "the declared cap, and an override would record "
                    "debt judged under a different cap as if it were "
                    "the whole. Re-run without --limit. Nothing was "
                    "written."
                ],
                status="FAIL",
                fields={"error": "save-baseline-with-slice"},
            ),
        )
    found = script_cap(
        _root(ctx),
        limit=limit,
        baseline=getattr(ctx.args, "baseline", None),
        save_baseline=save_baseline,
        allow_raise=allowance,
        baseline_base=getattr(ctx.args, "baseline_base", None) or None,
        landing_with=landing_with,
        change_base=getattr(ctx.args, "change_base", None) or None,
        whole_tree_save=False,
    )
    # A save is an act, not a gate: the gate-off wrap stands
    # only on the read form (issue #1751).
    if not save_baseline and gate_off(_root(ctx), "script-cap"):
        found = measured_not_blocking(found, "script-cap", _root(ctx))
    return _emit(ctx, found)


def dupes_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        dupes_check(
            _root(ctx),
            lang=str(getattr(ctx.args, "lang", "all") or "all"),
            min_lines=int(getattr(ctx.args, "min_lines", 4) or 4),
            min_block=int(getattr(ctx.args, "min_block", 8) or 8),
            min_run=int(getattr(ctx.args, "min_run", 4) or 4),
            min_clone=int(getattr(ctx.args, "min_clone", 6) or 6),
            gate=bool(getattr(ctx.args, "gate", False)),
            gate_score=int(getattr(ctx.args, "gate_score", 12) or 12),
            top=int(getattr(ctx.args, "top", 40) or 40),
        ),
    )


def extract_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        extract_check(
            _root(ctx),
            key=str(getattr(ctx.args, "key", "") or "") or None,
            owner=str(getattr(ctx.args, "owner", "") or "") or None,
            new_module=str(getattr(ctx.args, "new_module", "") or "") or None,
            # No `or SCRIPT_CAP_BYTES` here: an explicit --limit 0
            # must reach extract_check's refusal, not be silently
            # replaced by the default.
            limit=int(
                getattr(ctx.args, "limit", None)
                if getattr(ctx.args, "limit", None) is not None
                else SCRIPT_CAP_BYTES
            ),
            lang=str(getattr(ctx.args, "lang", "all") or "all"),
            min_lines=int(getattr(ctx.args, "min_lines", 4) or 4),
            min_block=int(getattr(ctx.args, "min_block", 8) or 8),
            min_run=int(getattr(ctx.args, "min_run", 4) or 4),
            min_clone=int(getattr(ctx.args, "min_clone", 6) or 6),
            gate_score=int(getattr(ctx.args, "gate_score", 12) or 12),
        ),
    )


def unused_cmd(ctx) -> tuple[str, dict]:
    limit = int(getattr(ctx.args, "limit", 24) or 24)
    paths = list(getattr(ctx.args, "paths", None) or [])
    baseline = getattr(ctx.args, "baseline", None) or None
    plan_out = getattr(ctx.args, "plan_out", None) or None
    chunk = getattr(ctx.args, "chunk", None) or None
    if paths or baseline or plan_out or chunk:
        from godot_qa.unusedchunk.cmd import chunk_found

        return _emit(ctx, chunk_found(_root(ctx), paths, baseline, plan_out, chunk, limit))
    return _emit(ctx, unused_check(_root(ctx), limit=limit))
