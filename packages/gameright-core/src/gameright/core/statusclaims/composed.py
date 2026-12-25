from __future__ import annotations
from .lines import _display


def section_lines_composed(section: dict) -> list[str]:
    """The ledger's lines for a composed report (issue #961):
    the composition rule the Status Update flow's ``generate``
    renders by — live state in the report, archaeology as
    counts. A collision is live state: it is named, short
    (repo, issue, both agents — never the claim comments' own
    text, which the delivered report does not relay). An
    unread board is a live unknown and is named. A board
    declared off is named as the declaration it is. The
    standing history — lapsed, released, malformed and
    unrecorded claims — is carried as one counts line,
    its enumeration's home
    named: this module's standalone run, whose detailed
    output carries every line. The full enumeration stands
    in :func:`section_lines` for the surfaces that carry it
    (the standalone run, and ``status report`` as it stands);
    this form is the delivered report's."""
    counts = section["counts"]
    lines: list[str] = []
    for repo_entry in section["repos"]:
        name = _display(repo_entry["repo"])
        if repo_entry["verdict"] == "off":
            lines.append(
                f"Claims check: {name}'s claims mode is off "
                "in the status config, so the ledger does "
                "not read that board — it stands named off "
                "here, not missing, and not read as holding "
                "no claims."
            )
            continue
        if repo_entry["verdict"] == "unverified":
            lines.append(
                f"Claims check: {name}'s board could not be "
                f"read ({repo_entry.get('problem', '')}), so "
                "its claims are unverified — the ledger "
                "cannot say who holds what there."
            )
            continue
        for item in repo_entry["issues"]:
            if item["verdict"] != "collision":
                continue
            standing = next(
                c for c in item["claims"] if c["state"] == "standing"
            )
            others = [
                c["agent"] for c in item["claims"]
                if c["state"] == "colliding"
            ]
            lines.append(
                f"Claims check: {name} #{item['issue']} stands "
                f"under two live claims — {standing['agent']} "
                "holds it, and "
                + ", ".join(others)
                + " claims it live too. The first claim "
                "stands (§3); resolve the collision on the "
                "issue."
            )
    history = (
        counts["lapsed"] + counts["released"] + counts["malformed"]
        + counts.get("unrecorded", 0)
    )
    if history:
        lines.append(
            f"Claims check: {counts['lapsed']} lapsed, "
            f"{counts['released']} released, "
            f"{counts['malformed']} malformed and "
            f"{counts.get('unrecorded', 0)} unrecorded "
            "claim(s) stand in the boards' history — counted "
            "here, not enumerated; the full enumeration "
            "stands in the claims ledger's detailed output "
            "(`gameright status claims-check`)."
        )
    if counts["collisions"]:
        lines.append(
            "Claims check: the collisions above are the "
            "live state — no issue may stand under two live "
            "claims."
        )
    elif not history and section["state"] == "clean":
        if counts["claims"]:
            lines.append(
                "Claims check: every live claim on the "
                "watched boards stands alone — the ledger "
                "is clean."
            )
        else:
            lines.append(
                "Claims check: no claims stand on any "
                "watched board — the ledger is empty, as read."
            )
    return lines
