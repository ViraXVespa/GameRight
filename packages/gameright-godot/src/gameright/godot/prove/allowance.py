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


def _raise_allowance(
    ctx, save_baseline: str | None
) -> tuple[tuple[str, str] | None, Found | None]:
    """(allowance, refusal) — the #472 raise flags, validated at
    the command boundary: --allow-raise and --raise-issue are a
    pair, and the pair only means anything with --save-baseline
    (it authorises a re-save's upward moves, recorded on the
    entries it moves). The generic half carries the same helper
    in gameright.prove; the packages stay independent."""
    reason = getattr(ctx.args, "allow_raise", None)
    issue = getattr(ctx.args, "raise_issue", None)
    if reason is None and issue is None:
        return None, None
    if not save_baseline:
        return None, Found(
            lines=[
                "--allow-raise authorises a re-save's upward "
                "moves and records them on the entries it moves; "
                "without --save-baseline there is no re-save for "
                "it to authorise. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "allow-raise-without-save"},
        )
    if reason is None or issue is None:
        return None, Found(
            lines=[
                "--allow-raise and --raise-issue are a pair: the "
                "reason the raise is deliberate and the issue "
                "that authorises it are both recorded on the "
                "entry. Supply both. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "allow-raise-incomplete"},
        )
    return (reason, issue), None


def _landing_ref(
    ctx, save_baseline: str | None
) -> tuple[str | None, Found | None]:
    """(ref, refusal) — the #661 landing flag, validated at the
    command boundary: --landing-with names the incoming side
    of the merge a baseline save lands with, and it only means
    anything with --save-baseline (the derivation it selects
    is a save). The generic half carries the same helper in
    gameright.prove; the packages stay independent."""
    ref = getattr(ctx.args, "landing_with", None) or None
    if ref is None:
        return None, None
    if not save_baseline:
        return None, Found(
            lines=[
                "--landing-with names the incoming ref a "
                "baseline save is derived at landing with; "
                "without --save-baseline there is no save for "
                "it to derive. Nothing was written."
            ],
            status="FAIL",
            fields={"error": "landing-without-save"},
        )
    return ref, None
