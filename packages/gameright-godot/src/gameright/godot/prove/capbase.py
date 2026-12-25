from __future__ import annotations
from gameright.core.found import Found


def _script_cap_change_base(
    baseline: str | None,
    baseline_base: str | None,
    change_base: str | None,
    fields: dict,
    lines: list[str],
    save_baseline: str | None,
    sliced: bool,
):
    """Refuse a --change-base request that cannot be judged; None when it can."""
    if change_base is not None:
        if save_baseline:
            return Found(
                lines=lines + [
                    "--change-base judges a change against the "
                    "base's baseline; --save-baseline writes this "
                    "tree's baseline. The two do not join: the "
                    "save is a banking act, the change judgement "
                    "banks nothing. Drop one of the two. Nothing "
                    "was judged or written."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-save",
                    "change_base": change_base,
                },
            )
        if baseline_base is not None:
            return Found(
                lines=lines + [
                    "--change-base anchors the judgement on the "
                    "base's baseline and reads this tree's file "
                    "as claims; --baseline-base judges this "
                    "tree's file against a ref. The two anchors "
                    "do not join. Drop one of the two. Nothing "
                    "was judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-baseline-base",
                    "change_base": change_base,
                },
            )
        if baseline is not None and not baseline:
            return Found(
                lines=lines + [
                    "--change-base judges the change against "
                    "the baseline at the base ref, but the "
                    "baseline is disabled here (--baseline \"\"), "
                    "so there is no baseline judgement for it to "
                    "anchor. Drop one of the two. Nothing was "
                    "judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-without-baseline",
                    "change_base": change_base,
                },
            )
        if sliced:
            return Found(
                lines=lines + [
                    "--change-base judges the whole standing "
                    "baseline at the base ref under the standing "
                    "cap, and a --limit run judges under a "
                    "different cap — the two do not join. "
                    "Re-run without --limit. Nothing was judged."
                ],
                status="FAIL",
                fields={
                    **fields,
                    "error": "change-base-with-slice",
                    "change_base": change_base,
                },
            )
    return None

