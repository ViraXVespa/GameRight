"""The claim command's release act (issue #681): the
claim's other half, carried separately so each act's
module stands on its own.

The release posts the release block in the grammar
the ledger parses (``statusclaimtext`` composes it),
verified by the ledger's own re-read: the hold must
show released, and the ``claimed`` and ``active``
labels are removed only when no live claim remains
on the issue — another holder's live claim keeps
them standing, and the lines say why they stay. The
guards stand in :func:`run_release`: the release
must name the standing claim's own agent, a lapsed
claim is already back in the pool, and an
already-released hold completes idempotently, as a
standing claim does on the claim side.
"""
from __future__ import annotations

from . import statusclaimboard as board
from . import statusclaims
from . import statusclaimtext as text
from .found import Found
from .statusclaimact import Act, live_claims, scope_words




def run_release(
    act: Act, entry: dict | None, note: str
) -> Found:
    repo, issue, agent = act.repo, act.issue, act.agent
    own = None
    if entry:
        for claim in entry["claims"]:
            if claim["agent"] == agent:
                own = claim
                break
    if own is None:
        holders = live_claims(entry)
        if holders:
            standing = holders[0]
            return act.fail(
                "not-the-holder",
                f"{agent} holds no claim on "
                f"{repo} #{issue} to release — the "
                f"standing claim is "
                f"{standing['agent']}'s "
                f"({scope_words(standing)}, claimed "
                f"{standing['date']}). A release must "
                "name its own agent: identity lives "
                "in the grammar, and one agent's "
                "release does not end another's hold.",
            )
        return act.fail(
            "no-claim",
            f"no claim by {agent} stands on "
            f"{repo} #{issue} — there is nothing for "
            "this release to end.",
        )
    act._carry(own)
    if own["state"] == "lapsed":
        return act.fail(
            "already-lapsed",
            f"{agent}'s claim on {repo} #{issue} "
            f"({scope_words(own)}, claimed "
            f"{own['date']}) has already lapsed — "
            f"its last activity stands at "
            f"{own['last_activity']}, past the "
            "protocol's 2-hour expiry, so the issue "
            "already stands back in the pool. There "
            "is nothing for a release to end.",
        )
    if own["state"] == "released":
        act.lines.append(
            f"{agent}'s claim on {repo} #{issue} "
            f"({scope_words(own)}, claimed "
            f"{own['date']}) already stands released "
            f"({own['released_at']}) — no second "
            "release was posted; the act completes "
            "around it."
        )
    else:
        refusal = _post_release(act, own, note)
        if refusal is not None:
            return refusal
    return _verify_release(act)

def _post_release(
    act: Act, own: dict, note: str
) -> Found | None:
    repo, issue, agent = act.repo, act.issue, act.agent
    date_text = act.moment.date().isoformat()
    body = text.release_block(agent, date_text, note)
    parsed = statusclaims.parse_release_record(body)
    if parsed is None or "malformed" in parsed:
        return act.fail(
            "misshapen-block",
            "the composed release block does not "
            "parse in the ledger's grammar — it was "
            "not posted. The defect is the tool's, "
            "and it is named rather than posted past.",
        )
    url = board.post_comment(repo, issue, body) or ""
    if not url:
        return act.fail(
            "post-failed",
            f"the release comment could not be "
            f"posted to {repo} #{issue} through "
            "`gh` — nothing was applied: the claim "
            "still stands, and the label was not "
            "attempted.",
        )
    act.lines.append(
        f"release posted to {repo} #{issue} ({url}): "
        f"{agent}'s hold ({scope_words(own)}, "
        f"claimed {own['date']}) ends at the "
        f"release, Date: {date_text}."
    )
    return None

def _verify_release(act: Act) -> Found:
    repo, issue, agent = act.repo, act.issue, act.agent
    record2, entry2, problem = act.reread()
    if record2 is None:
        return act.fail(
            "unverified",
            "the act's verification re-read failed: "
            + problem,
        )
    own2 = None
    if entry2:
        for claim in entry2["claims"]:
            if claim["agent"] == agent:
                own2 = claim
                break
    if own2 is None or own2["state"] != "released":
        return act.fail(
            "unverified",
            "the verification re-read does not show "
            f"{agent}'s claim on {repo} #{issue} as "
            "released — the act does not claim a "
            "success its own reader cannot see.",
        )
    remaining = live_claims(entry2)
    if remaining:
        holder = remaining[0]
        act.lines.append(
            f"verified by the ledger's re-read: the "
            f"release stands, and the "
            f"{board.CLAIM_LABEL} label stays on "
            f"{repo} #{issue}, the "
            f"{board.ACTIVE_LABEL} label with it — "
            f"{holder['agent']}'s live claim "
            f"({scope_words(holder)}, claimed "
            f"{holder['date']}) still holds the "
            "issue, and the labels are the issue's, "
            "not one holder's."
        )
        act.lines.append(act.provenance_line())
        return Found(
            lines=act.lines, status="PASS", fields=act.fields
        )
    # No live claim remains: the pair comes off,
    # whichever of the two stands.
    standing_labels = board.label_names(record2)
    removed: list[str] = []
    for label in (board.CLAIM_LABEL, board.ACTIVE_LABEL):
        if label not in standing_labels:
            continue
        if not board.edit_label(repo, issue, add=False, label=label):
            return act.fail(
                "half-act-label",
                f"the release stands in the ledger, "
                f"but removing the {label} label "
                "through `gh issue edit` failed — "
                "the act is a half-act: the hold is "
                "ended and the board's label cache "
                "still shows it. Re-running the "
                "release completes the act.",
            )
        removed.append(label)
    if removed == [board.CLAIM_LABEL, board.ACTIVE_LABEL]:
        taken = (
            f"the {board.CLAIM_LABEL} and "
            f"{board.ACTIVE_LABEL} labels are removed"
        )
    elif removed:
        taken = f"the {removed[0]} label is removed"
    else:
        taken = (
            f"the {board.CLAIM_LABEL} and "
            f"{board.ACTIVE_LABEL} labels do not stand"
        )
    act.lines.append(
        f"verified by the ledger's re-read: the "
        f"release stands, no live claim remains "
        f"on {repo} #{issue}, and {taken} — "
        "the issue stands back in the pool."
    )
    act.lines.append(act.provenance_line())
    return Found(
        lines=act.lines, status="PASS", fields=act.fields
    )
