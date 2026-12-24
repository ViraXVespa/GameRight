"""baselines — the registry handler (issue #735).

Split out of baselinereport.py along the command seam: the
report and save live there; this module is the boundary —
the raise pair validated in the #472 shape (a pair, and
only with --save; a half-pair refuses before any write),
and --landing-with validated in the #661 shape (it selects
the save's derivation form, so without --save there is no
derivation for it to select). The growth-ledger modes
(issue #760) are validated in the same spirit: each is
its own act — a judgement read or the landing assembly —
and combines with nothing else on the command.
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
    render_flag = bool(getattr(ctx.args, "render", False))
    landing_with = getattr(ctx.args, "landing_with", None) or None
    if render_flag and not (save_flag and landing_with is not None):
        return _emit(
            ctx,
            Found(
                lines=[
                    "--render names the derivation as a "
                    "render invokes it (the generated-surfaces "
                    "render's form, issue #1943); it selects "
                    "the landing derivation, so it stands only "
                    "with --save --landing-with together. "
                    "Nothing was written."
                ],
                status="FAIL",
                fields={"error": "render-without-landing"},
            ),
        )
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
    assemble_ref = getattr(ctx.args, "assemble_ledger", None) or None
    ledger_ref = getattr(ctx.args, "ledger_base", None) or None
    if assemble_ref is not None or ledger_ref is not None:
        if assemble_ref is not None and ledger_ref is not None:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "--assemble-ledger performs the "
                        "growth ledger's landing assembly "
                        "and --ledger-base judges the "
                        "standing ledger; each is its own "
                        "act, and the two do not combine. "
                        "Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "ledger-modes-combined"},
                ),
            )
        if save_flag or landing_with is not None or allowance is not None:
            return _emit(
                ctx,
                Found(
                    lines=[
                        "The growth-ledger modes "
                        "(--assemble-ledger, --ledger-base) "
                        "are their own acts and do not "
                        "combine with --save, --landing-with "
                        "or the raise pair: the re-save "
                        "protocol banks the baselines, and "
                        "the ledger's records are assembled "
                        "from the banked moves afterwards, "
                        "at landing. Nothing was written."
                    ],
                    status="FAIL",
                    fields={"error": "ledger-mode-with-save"},
                ),
            )
    if landing_with is not None or assemble_ref is not None:
        # The landing-derived modes (issue #944): they read
        # the standing baselines at a git ref, and under the
        # none posture they stand down by name — the standing
        # judge (no landing mode named) works in every state.
        from gameright.core.found import git_stand_down

        down = git_stand_down(
            _root(ctx), "The baselines landing",
            "the derivation of the standing baselines at "
            "the landing ref — there is no git history to "
            "read them at",
        )
        if down is not None:
            return _emit(ctx, down)
    return _emit(
        ctx,
        baselines_report(
            _root(ctx),
            save=save_flag,
            allowance=allowance,
            landing_with=landing_with,
            assemble_ledger=assemble_ref,
            ledger_base=ledger_ref,
            render=render_flag,
        ),
    )
