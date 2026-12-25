from __future__ import annotations


PROVENANCE = (
    "the act and its verification read the issue through "
    "`gh` at {at}: the issue's body, comments and labels "
    "from `gh issue view --json body,comments,labels,"
    "state`, the repo's open PRs from `gh pr list --state "
    "open --json number,title,body,createdAt,updatedAt`; "
    "the claim and release blocks are composed by the "
    "tool and verified against the claims ledger's own "
    "grammar before posting; the labels are applied "
    "(and created, when the board lacks them) through "
    "`gh` in the same act"
)


def live_claims(entry: dict | None) -> list[dict]:
    """The claims the ledger reads live on an issue —
    the standing one and any colliding later one."""
    if not entry:
        return []
    return [
        claim
        for claim in entry["claims"]
        if claim["state"] in ("standing", "colliding")
    ]


def scope_words(claim: dict) -> str:
    door = claim.get("door") or ""
    job = claim.get("job") or ""
    if door:
        name = f"{door}.{job}" if job else door
        if claim.get("batch"):
            return f"door {name}, batch {claim['batch']}"
        return f"door {name} (no row)"
    exception = claim.get("exception") or ""
    if exception:
        return f"no door ({exception})"
    if claim.get("batch"):
        return f"row {claim['row']}, batch {claim['batch']}"
    return f"row {claim['row']}"
