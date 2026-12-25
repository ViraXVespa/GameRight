from __future__ import annotations

import copy

from .citations import _citations, _derived_status, _stamp_head_words, _stands_ahead

def _derive_item_states(
    items: list[dict],
    issue_states: dict[int, str] | None,
    stamp: dict | None,
    head: dict | None,
) -> tuple[dict | None, dict[str, str], bool, dict[str, str | None] | None]:
    """Derive cited items' states from the board read (or reuse a
    matching run stamp), mutating ``items`` in place; returns
    ``(derivation, outcomes, stamp_reused, fingerprint)``."""
    # Derivation, before any counting: cited items take their
    # state from the board read; the rest keep the stored state
    # (a manual item's declared state, or an uncited item's —
    # there is nothing to derive for either). When the read
    # cannot cover every citation, nothing is derived: the
    # counts below stand on the stored statuses and the section
    # says so, so the provenance printed beside them never
    # covers a non-derived figure.
    cited = [(it, _citations(it)) for it in items]
    cited = [(it, nums) for it, nums in cited if nums]
    # The citation fingerprint (issue #875): the derivation's
    # exact inputs from this run's board read — each cited
    # number's state, or None where the read did not cover it
    # (or where no board read stands behind the summary at
    # all). A stored stamp whose head and fingerprint both
    # match this run's has already paid for this derivation:
    # its outcomes are applied below and named as reused.
    fingerprint: dict[str, str | None] | None = None
    if cited:
        fingerprint = {}
        for _item, nums in cited:
            for number in nums:
                fingerprint[str(number)] = (
                    issue_states.get(number)
                    if issue_states is not None
                    else None
                )
    outcomes: dict[str, str] = {}
    stamp_reused = False
    stored_derivation = (
        stamp.get("derivation") if isinstance(stamp, dict) else None
    )
    derivation: dict | None = None
    if (
        cited
        and isinstance(stamp, dict)
        and head is not None
        and isinstance(stored_derivation, dict)
        and stamp.get("head") == head
        and stamp.get("citations") == fingerprint
    ):
        stamp_reused = True
        outcomes = dict(stamp.get("items") or {})
        for item, _nums in cited:
            if item["id"] in outcomes:
                item["status"] = outcomes[item["id"]]
        derivation = copy.deepcopy(stored_derivation)
        derivation["reused_stamp"] = {
            "run_at": stamp["run_at"],
            "head": _stamp_head_words(head),
        }
    elif cited:
        if issue_states is None:
            derivation = {
                "state": "source-state",
                "reason": (
                    "the roadmap was read from a local checkout; "
                    "the packet derives item state only from the "
                    "live issue read that stands behind a GitHub "
                    "roadmap read, and no such read stands behind "
                    "this summary"
                ),
            }
        else:
            missing = [
                (it, [n for n in nums if n not in issue_states])
                for it, nums in cited
            ]
            missing = [(it, nums) for it, nums in missing if nums]
            if missing:
                names = ", ".join(
                    f"item {it['id']} (issue "
                    f"{', '.join(str(n) for n in nums)})"
                    for it, nums in missing
                )
                derivation = {
                    "state": "source-state",
                    "reason": (
                        f"the issue(s) cited by {names} could not "
                        "be read in this run's GitHub read of the "
                        "repo's issues — the read failed to cover "
                        "them; a partial read is no read"
                    ),
                }
            else:
                changed: list[str] = []
                ahead: list[str] = []
                for it, nums in cited:
                    derived = _derived_status(
                        [issue_states[n] for n in nums]
                    )
                    if _stands_ahead(it, derived):
                        # The stated item (#757): its stored
                        # status stands ahead of the board's
                        # derivation on its `ahead:` evidence,
                        # so the stored status is the state the
                        # counts carry — named in the derivation
                        # entry's `ahead` list, not `changed`:
                        # the source and the board do not
                        # disagree here, the source declares a
                        # standing lead.
                        ahead.append(it["id"])
                        continue
                    if derived != it["status"]:
                        it["status"] = derived
                        changed.append(it["id"])
                derivation = {"state": "live", "changed": changed}
                if ahead:
                    derivation["ahead"] = ahead
                outcomes = {
                    item["id"]: item["status"] for item, _nums in cited
                }
    return derivation, outcomes, stamp_reused, fingerprint
