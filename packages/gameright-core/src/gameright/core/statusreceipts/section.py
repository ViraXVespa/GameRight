from __future__ import annotations
from datetime import datetime, timezone
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts


PROVENANCE = (
    "merges derived from the board through `gh` (the "
    "repo's merged PRs with their merge instants) at "
    "{at}; the batch read from {source}; the window "
    "{since} .. {until} as given, both ends inclusive"
)


def _public(entry: dict) -> dict:
    """One merge record as the section carries it: the
    number, the title, and the merge instant as ISO text
    (or None for an unplaced merge)."""
    merged_at = entry["merged_at"]
    return {
        "number": entry["number"],
        "title": entry["title"],
        "merged_at": _iso(merged_at) if merged_at is not None else None,
    }


def _public_claim(claim: dict) -> dict:
    """One unconfirmed claim as the section carries it:
    the number named and the board's reason no merge
    stands under it — no title, no merge instant, so it
    never goes through ``_public`` (issue #594)."""
    return {"number": claim["number"], "reason": claim["reason"]}


def compute_section(
    verdicts: list[dict],
    batch: dict,
    batch_source: str,
    since: datetime,
    until: datetime,
    moment: datetime,
) -> dict:
    """The check's section. Its state is ``unverified``
    when any board went unread, ``incomplete`` when any
    defect stands — a missing, ambiguous or unconfirmed
    naming, or a merge claimed in a line that names no
    PR — and ``complete`` otherwise."""
    counts = {
        "covered": 0, "missing": 0, "ambiguous": 0,
        "unconfirmed": 0, "outside": 0,
        "unnamed_claims": len(batch["unnamed_claims"]),
    }
    repos: list[dict] = []
    for verdict in verdicts:
        carried = {"repo": verdict["repo"], "verdict": verdict["verdict"]}
        if verdict["verdict"] == "unverified":
            carried["problem"] = verdict["problem"]
        else:
            for key in ("covered", "missing", "ambiguous", "outside"):
                carried[key] = [_public(entry) for entry in verdict[key]]
                counts[key] += len(verdict[key])
            carried["unconfirmed"] = [
                _public_claim(claim) for claim in verdict["unconfirmed"]
            ]
            counts["unconfirmed"] += len(verdict["unconfirmed"])
            carried["unplaced"] = verdict["unplaced"]
        repos.append(carried)
    if any(verdict["verdict"] == "unverified" for verdict in verdicts):
        state = "unverified"
    elif (
        counts["missing"]
        or counts["ambiguous"]
        or counts["unconfirmed"]
        or counts["unnamed_claims"]
    ):
        state = "incomplete"
    else:
        state = "complete"
    return {
        "state": state,
        "repos": repos,
        "counts": counts,
        "unnamed_claims": batch["unnamed_claims"],
        "window": {"since": _iso(since), "until": _iso(until)},
        "provenance": PROVENANCE.format(
            at=_iso(moment), source=batch_source,
            since=_iso(since), until=_iso(until),
        ),
    }


def _display(repo: str) -> str:
    return repo.rsplit("/", 1)[-1]


def _merge_words(entry: dict) -> str:
    title = entry["title"]
    words = f"PR #{entry['number']}"
    if title:
        words += f" ({title})"
    if entry["merged_at"]:
        words += f", merged at {entry['merged_at']}"
    return words


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every defect named
    with its PR number and its reason, every confirmed
    outside-window naming stated, and the state itself
    stated — agreement needs no line per merge, the
    closing line carries it."""
    lines: list[str] = []
    for entry in section["repos"]:
        name = _display(entry["repo"])
        if entry["verdict"] == "unverified":
            lines.append(
                f"Receipts check: {name}'s board could not "
                f"be read ({entry['problem']}), so its "
                "merges are unverified — the check cannot "
                "call a batch complete over a board it did "
                "not read."
            )
            continue
        for merge in entry["missing"]:
            lines.append(
                f"Receipts check: {_merge_words(merge)} on "
                f"{name} stands in the window, but the "
                "batch never names it — the batch is "
                "incomplete."
            )
        for merge in entry["ambiguous"]:
            lines.append(
                f"Receipts check: {_merge_words(merge)} on "
                f"{name} — the batch names "
                f"#{merge['number']} only bare, never in "
                "the checkable form (PR #N), so the naming "
                "is ambiguous: counted neither as covered "
                "nor as missing, and the batch does not "
                "pass until the merge is named as a PR."
            )
        for claim in entry["unconfirmed"]:
            lines.append(
                f"Receipts check: the batch names PR "
                f"#{claim['number']} on {name} as merged, "
                f"but {claim['reason']} — a receipt "
                "claiming a merge that did not happen."
            )
        if entry["outside"]:
            named = ", ".join(
                f"PR #{merge['number']}" for merge in entry["outside"]
            )
            lines.append(
                f"Receipts check: the batch also names "
                f"{named} on {name}, confirmed merged "
                "outside the window — a late receipt is a "
                "true statement, stated here, not a defect."
            )
    for claim in section["unnamed_claims"]:
        lines.append(
            "Receipts check: the batch claims a merge in "
            "a line that names no PR at all — "
            f"\"{claim if len(claim) <= 120 else claim[:117] + '...'}\" "
            "— so the claim cannot be checked; name the "
            "PR (PR #N) or the claim stands ambiguous."
        )
    counts = section["counts"]
    state = section["state"]
    window = section["window"]
    if state == "complete":
        lines.append(
            f"Receipts check: every merge on the named "
            f"board(s) in the window {window['since']} .. "
            f"{window['until']} is named in the batch in "
            "the checkable form, and every merge the "
            "batch names is confirmed by its board "
            f"({counts['covered']} covered, "
            f"{counts['outside']} confirmed outside the "
            "window) — the batch is complete for the "
            "window. The gloss stays hand-written; this "
            "gate judges coverage only."
        )
    elif state == "incomplete":
        lines.append(
            "Receipts check: the batch does not cover "
            f"the window {window['since']} .. "
            f"{window['until']} — the defects above stand "
            "between the batch and a send a reader can "
            "trust mechanically."
        )
    else:
        lines.append(
            "Receipts check: a board above could not be "
            "read, so the batch's coverage of the window "
            f"{window['since']} .. {window['until']} is "
            "unverified — never reported complete over an "
            "unread board."
        )
    return lines
