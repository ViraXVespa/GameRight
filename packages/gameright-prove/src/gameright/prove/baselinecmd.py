"""baselines — the registry handler (issue #735).

Split out of baselinereport.py along the command seam: the
report and save live there; this module is the boundary —
the raise pair validated in the #472 shape (a pair, and
only with --save; a half-pair refuses before any write),
and --landing-with validated in the #661 shape (it selects
the save's derivation form, so without --save there is no
derivation for it to select).
"""
from __future__ import annotations

from gameright.core.found import Found

from .baselinereport import baselines_report


def baselines_cmd(ctx) -> tuple[str, dict]:
    """The registry handler for `gameright prove baselines`."""
    from .prove import _emit, _root

    save_flag = bool(getattr(ctx.args, "save", False))
    reason = getattr(ctx.args, "allow_raise", None)
    issue = getattr(ctx.args, "raise_issue", None)
    allowance = None
    if reason is not None or issue is not None:
        if not save_flag:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "--allow-raise authorises a re-save's "
                        "upward moves and records them on the "
                        "entries it moves; without --save there "
                        "is no re-save for it to authorise. "
                        "Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "allow-raise-without-save"},
                ),
            )
        if reason is None or issue is None:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "--allow-raise and --raise-issue are a "
                        "pair: the reason the raise is deliberate "
                        "and the issue that authorises it are "
                        "both recorded on the entry. Supply both. "
                        "Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "allow-raise-incomplete"},
                ),
            )
        allowance = (reason, issue)
    landing_with = getattr(ctx.args, "landing_with", None) or None
    if landing_with is not None and not save_flag:
        return _emit(
            ctx,
            Found(
                lines=[
                    "--landing-with names the incoming ref "
                    "the standing baselines are derived at "
                    "landing with; without --save there is "
                    "no derivation for it to select. "
                    "Nothing was written."
                ],
                status="FAIL",
                fields={"error": "landing-without-save"},
            ),
        )
    return _emit(
        ctx,
        baselines_report(
            _root(ctx),
            save=save_flag,
            allowance=allowance,
            landing_with=landing_with,
        ),
    )
