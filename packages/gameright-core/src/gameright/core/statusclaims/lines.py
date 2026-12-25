from __future__ import annotations


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def _scope_words(claim: dict) -> str:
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


def section_lines(section: dict) -> list[str]:
    """The ledger's plain-words lines: every collision named
    with both claimants, every lapsed claim flagged, every
    malformed claim named with its defect, every unread
    board named as unverified — and the clean state stated
    as itself. A collision is printed on the surface the
    report exists for, never carried silently."""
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
            issue = item["issue"]
            if item["verdict"] == "collision":
                standing = next(
                    c for c in item["claims"] if c["state"] == "standing"
                )
                for claim in item["claims"]:
                    if claim["state"] != "colliding":
                        continue
                    lines.append(
                        f"Claims check: {name} #{issue} stands "
                        f"under two live claims — "
                        f"{standing['agent']} "
                        f"({_scope_words(standing)}, claimed "
                        f"{standing['date']}) holds it, and "
                        f"{claim['agent']} "
                        f"({_scope_words(claim)}, claimed "
                        f"{claim['date']}) claims it live too. "
                        "The first claim stands (§3); the "
                        "later claim is a collision to resolve "
                        "on the issue."
                    )
            for claim in item["claims"]:
                if claim["state"] == "released":
                    lines.append(
                        f"Claims check: {claim['agent']}'s "
                        f"claim on {name} #{issue} "
                        f"({_scope_words(claim)}, claimed "
                        f"{claim['date']}) was released "
                        f"({claim['released_at']}) — the "
                        "issue stands back in the pool."
                    )
                if claim["state"] == "lapsed":
                    lines.append(
                        f"Claims check: {claim['agent']}'s "
                        f"claim on {name} #{issue} "
                        f"({_scope_words(claim)}, claimed "
                        f"{claim['date']}) has lapsed — no PR "
                        "and no progress note within 2 hours "
                        f"of its last activity "
                        f"({claim['last_activity']}); the issue "
                        "stands back in the pool."
                    )
            for attempt in item["malformed"]:
                opener = (
                    "/release"
                    if attempt.get("kind") == "release"
                    else "/claim"
                )
                stands = (
                    "that comment stands as no release."
                    if opener == "/release"
                    else "that comment stands as no claim."
                )
                lines.append(
                    f"Claims check: {name} #{issue} carries a "
                    f"comment that opens with {opener} but "
                    f"does not parse — {attempt['defect']} "
                    f"— so {stands}"
                )
            for claim in item["claims"]:
                if claim["state"] == "unrecorded":
                    lines.append(
                        f"Claims check: {name} #{issue} stands "
                        "assigned with no standing claim in "
                        "the journal's derivation — held on "
                        "the board, its holder unrecorded: a "
                        "hand-set assignment stands outside "
                        "the claims protocol until a worker's "
                        "start on the issue effects its claim "
                        "(issue #1460, GR #1729)."
                    )
            if item.get("assignment_fossil"):
                lines.append(
                    f"Claims check: {name} #{issue}'s "
                    "assignment still stands over a hold "
                    "that no longer lives — the sweep "
                    "clears the fossil; the pool already "
                    "reads the issue as returned."
                )
    state = section["state"]
    if state == "clean":
        if counts["claims"]:
            lines.append(
                "Claims check: every live claim on the "
                "watched boards stands alone, and no lapsed "
                "or malformed claim stands — the ledger is "
                "clean."
            )
        else:
            lines.append(
                "Claims check: no claims stand on any "
                "watched board — the ledger is empty, as read."
            )
    elif state == "collision":
        lines.append(
            "Claims check: the lines above name the "
            "collisions — no issue may stand under two live "
            "claims."
        )
    elif state == "flagged":
        lines.append(
            "Claims check: no issue stands under two live "
            "claims; the lapsed, released, malformed and "
            "unrecorded claims above are flagged on the "
            "ledger, as the protocol's lapse and release "
            "rules leave them."
        )
    else:
        lines.append(
            "Claims check: every board that could be read "
            "agrees with the lines above; the boards that "
            "could not be read are named there."
        )
    return lines


def _ledger_lines(section: dict) -> list[str]:
    """The ledger itself, one line per claim: who holds
    what, since when, and the state the gate computed."""
    lines: list[str] = []
    for repo_entry in section["repos"]:
        if repo_entry["verdict"] == "unverified":
            continue
        name = _display(repo_entry["repo"])
        for item in repo_entry["issues"]:
            for claim in item["claims"]:
                words = _scope_words(claim)
                if claim["state"] == "standing":
                    lines.append(
                        f"{name} #{item['issue']}: held by "
                        f"{claim['agent']} ({words}) since "
                        f"{claim['date']} — live, last "
                        f"activity {claim['last_activity']}."
                    )
                elif claim["state"] == "colliding":
                    lines.append(
                        f"{name} #{item['issue']}: also "
                        f"claimed live by {claim['agent']} "
                        f"({words}), claimed {claim['date']} "
                        "— a collision with the standing claim."
                    )
                elif claim["state"] == "released":
                    lines.append(
                        f"{name} #{item['issue']}: "
                        f"{claim['agent']}'s claim ({words}), "
                        f"claimed {claim['date']} — released "
                        f"{claim['released_at']}, the issue "
                        "back in the pool."
                    )
                elif claim["state"] == "unrecorded":
                    lines.append(
                        f"{name} #{item['issue']}: assigned, "
                        "with no standing claim in the "
                        "journal's derivation — held on the "
                        "board, its holder unrecorded."
                    )
                else:
                    lines.append(
                        f"{name} #{item['issue']}: "
                        f"{claim['agent']}'s claim ({words}), "
                        f"claimed {claim['date']} — lapsed, "
                        f"last activity {claim['last_activity']}."
                    )
    return lines
