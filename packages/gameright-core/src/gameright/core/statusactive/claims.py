from __future__ import annotations
import re
from datetime import datetime, timedelta, timezone
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts


LAPSE = timedelta(hours=2)


_CLAIM_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# The claims sweep's marker (issue #837): the sweep's own
# comments carry a hidden marker naming the act they
# record, and they are machinery, not progress — a lapse
# note counted as activity would revive the very hold it
# names as lapsed. Both claims readers therefore stand
# marked comments outside the activity computation
# entirely: they are no claim, no release, and no
# activity. The marker is defined here, in the family's
# base reader, and the ledger (`statusclaims`) and the
# sweep (`statusclaimssweep`) read it from here.
SWEEP_MARK = "gr-claims-sweep"


_SWEEP_MARKER = re.compile(
    r"<!--\s*" + SWEEP_MARK + r":(\w+)((?:\s+\w+=\S+)*)\s*-->"
)


def sweep_marker(body: object) -> tuple[str, dict] | None:
    """One comment's claims-sweep marker: (kind, fields)
    when the comment carries one, else None. The kinds
    and fields are the sweep's own record (`lapsed`,
    `collision`; `collisionlift` stands in older
    comments from before its cut, issue #1369); the
    readers here judge only that the marker stands,
    never what it says."""
    if not isinstance(body, str):
        return None
    m = _SWEEP_MARKER.search(body)
    if not m:
        return None
    return m.group(1), dict(
        pair.split("=", 1) for pair in m.group(2).split()
    )


def parse_claim(body: object) -> dict | None:
    """One comment's claim, in the protocol §3 grammar, or
    None when the comment carries none. The comment must open
    with ``/claim`` (its first non-blank line) and carry a
    ``Date:`` line naming a real YYYY-MM-DD date; the
    ``Agent:`` line is recorded when it stands. The ``Row:``
    line is part of the grammar but nothing here judges it,
    so it is not required of a comment this reader counts."""
    if not isinstance(body, str):
        return None
    lines = [line.strip() for line in body.splitlines()]
    lines = [line for line in lines if line]
    if not lines or lines[0] != "/claim":
        return None
    agent = ""
    date_text = ""
    for line in lines[1:]:
        if line.startswith("Agent:"):
            agent = line.partition(":")[2].strip()
        elif line.startswith("Date:"):
            date_text = line.partition(":")[2].strip()
    if not _CLAIM_DATE_RE.fullmatch(date_text):
        return None
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
    except ValueError:
        return None
    return {"agent": agent, "date": date_text}


def _comment_moment(rec: dict) -> datetime | None:
    return _parse_ts(rec.get("createdAt"))


def live_claim(
    comments: object, moment: datetime
) -> dict | None:
    """One open issue's live claim, or None. ``comments`` is
    the issue's comment records as gh returns them (``body``
    and ``createdAt``). The standing claim is the latest one
    (§3: first claim wins while it stands; a later claim on a
    lapsed issue is the standing one, and either way an
    earlier claim's window closed first). Its last activity
    is the later of the claim itself and any comment standing
    after it on the issue — a progress note, in the board's
    own record; the claims sweep's marked comments are
    machinery, not progress, and never count (see
    :data:`SWEEP_MARK`). The claim is live while that activity is
    within :data:`LAPSE` of the run instant, the boundary
    included: a claim exactly 2 hours old has had its
    2 hours, not more."""
    if not isinstance(comments, list):
        return None
    records = [rec for rec in comments if isinstance(rec, dict)]
    claims: list[tuple[datetime, dict]] = []
    instants: list[datetime] = []
    for rec in records:
        instant = _comment_moment(rec)
        if instant is None:
            continue
        if sweep_marker(rec.get("body")) is not None:
            # The claims sweep's own comment: its act
            # record, not activity (see SWEEP_MARK).
            continue
        instants.append(instant)
        parsed = parse_claim(rec.get("body"))
        if parsed is not None:
            claims.append((instant, parsed))
    if not claims:
        return None
    claimed_at, parsed = max(claims, key=lambda pair: pair[0])
    last_activity = max([claimed_at] + [t for t in instants if t >= claimed_at])
    if moment - last_activity > LAPSE:
        return None
    return {
        "agent": parsed["agent"],
        "date": parsed["date"],
        "claimed_at": _iso(claimed_at),
        "last_activity": _iso(last_activity),
    }


def _read_claims(
    repo: str, moment: datetime, form: str = "comment"
) -> tuple[list[dict] | None, str]:
    """(live claims, problem) for one repo's open issues:
    one entry per open issue carrying a live claim, naming
    the issue. A failed read is a problem and no list — the
    check names the unknown rather than reading silence as
    zero claims.

    On an assignment-form board (issue #1460), the live
    claim is read loosely from the board itself: an issue
    carrying an assignee whose record moved within the
    lapse window. The exact holder and hold state belong
    to the claims ledger's journal-backed read; this
    section needs only whether live work stands, so the
    proxy is stated rather than hidden."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads issue records through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    fields = (
        "number,assignees,updatedAt"
        if form == "assignment"
        else "number,comments"
    )
    records = _gh_json(
        "issue", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json", fields,
    )
    if not isinstance(records, list):
        source = (
            "issue assignments" if form == "assignment" else "issue comments"
        )
        return None, (
            f"could not read {source} from {repo} "
            "through `gh` (no network, or `gh` is not signed in)"
        )
    claims: list[dict] = []
    for rec in _entries(records):
        if form == "assignment":
            assignees = rec.get("assignees")
            updated = _parse_ts(rec.get("updatedAt"))
            if (
                not isinstance(assignees, list)
                or not assignees
                or updated is None
                or moment - updated > LAPSE
            ):
                continue
            claim = {
                "agent": "",
                "date": updated.date().isoformat(),
                "claimed_at": _iso(updated),
                "last_activity": _iso(updated),
            }
        else:
            claim = live_claim(rec.get("comments"), moment)
        if claim is not None:
            claims.append({"issue": rec["number"], **claim})
    claims.sort(key=lambda entry: entry["issue"])
    return claims, ""
