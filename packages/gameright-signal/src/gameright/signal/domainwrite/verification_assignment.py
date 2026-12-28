from __future__ import annotations

"""**The assignment crank** (GR #1579, slice 4):
the act that assigns every standing candidate
once. Its ground stands in the sibling module
`verification_assignments` — the candidates (the
derivation's own reading: an issue's newest entry
carrying an outcome no assignment row stands
for), the assignment record, and the record's
read. The crank itself: per candidate, the
platform act its outcome determines, judged
against the platform's standing read fresh in the
act — never from the layer's mirror, which lags
the platform it mirrors:

- `passed` on a full entry: the result stands on
  the face as the closing comment and the issue
  closes through the house's standing GitHub
  access (the ``gh`` the desks file with). Where
  the platform already stands it closed, the
  result posts as a comment alone — the face
  record is the act; the close is its consequence
  where the issue stands open.
- `passed` on a partial entry: the result stands
  on the face — the landed part verified, the
  issue standing on its remainder in the entry's
  own words. Nothing closes.
- `failed`: the result stands on the face (the
  outcome, its recorder, and its note — the
  judging record's name where the sweep recorded
  it), and the issue is reopened where the
  platform stands it closed: returned to the work
  on the platform as in the derivation.

The candidate read's transaction closes before
any platform act runs (the owner-notes consumer's
discipline: a subprocess act never stands inside
the cycle's reads), and each assignment's record
is written and committed as its act lands — the
record as durable as the act it records. A
platform refusal writes no row: the entry stands
unassigned, the refusal named in the crank's
return, and the next crank retries it.

The crank's drivers are the assignment consumer's
cycle and a desk's hand through the command, each
with its own runner standing in for the standing
tool in specimens.
"""

import subprocess

from . import verification_assignments
from .verification_assignments import record_assignment


def _run(argv, *, timeout=120):
    """One standing-tool invocation, answered whole —
    the owner-notes consumer's form."""
    proc = subprocess.run(
        argv, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def _act_for(row) -> str:
    """The act a candidate's outcome determines:
    a full pass closes, a partial pass leaves the
    issue standing on its remainder, a failure
    returns it to the work."""
    if row[7] == "passed":
        return "remainder" if row[5] else "closed"
    return "returned"


def _face_text(row) -> str:
    """The result as it stands on the issue's face:
    the outcome, its recorder and its note — the
    judging record's name where the sweep recorded
    it — and the assignment the outcome determines,
    in the design's own terms."""
    ground = f"recorded by {row[8]}"
    if row[9]:
        ground += f" — {row[9]}"
    landing = f"on the landing in PR #{row[10]}"
    if row[7] == "passed" and not row[5]:
        return (
            "**Verification: passed.** The outcome"
            f" stands {ground}, {landing}. A full"
            " pass is the issue's closure (GR"
            " #1579): this close is the outcome's"
            " assignment, not a merge consequence.")
    if row[7] == "passed":
        return (
            "**Verification: the landed part stands"
            f" passed.** The outcome stands {ground},"
            f" {landing}. The issue stands on its"
            f" remainder: {row[6]} (GR #1579).")
    return (
        "**Verification: failed — returned to the"
        f" work.** The outcome stands {ground},"
        f" {landing}. The issue stands returned in"
        " the verification derivation and re-enters"
        " verification on its next landing (GR"
        " #1579).")


def _platform_state(run, repo: str, number: int):
    """The issue's standing on the platform, read
    fresh in the act: 'OPEN' or 'CLOSED', or None
    where the platform does not answer — the act
    judges the platform from the platform, never
    from the layer's mirror."""
    import json

    try:
        code, out = run(
            ["gh", "issue", "view", str(number),
             "--repo", repo, "--json", "state"])
    except Exception:
        return None
    if code != 0:
        return None
    try:
        state = json.loads(out or "{}").get("state")
    except (ValueError, TypeError):
        return None
    return state if state in ("OPEN", "CLOSED") else None


def _assign_one(db, run, row, assigned, refused):
    """One candidate's assignment: the platform act
    its outcome determines, then its record. A
    refusal — the platform not answering, or an act
    it refuses — writes no row and names itself in
    the crank's refusals; the entry stands
    unassigned for the next crank."""
    entry_id, issue_id, repository_id = (
        int(row[0]), int(row[1]), int(row[2]))
    repo, number = row[3], int(row[4])
    subject = f"{repo}#{number}"
    act = _act_for(row)
    text = _face_text(row)
    state = _platform_state(run, repo, number)
    if state is None:
        refused.append(
            f"{subject}: the platform does not"
            f" answer its standing; no assignment"
            f" stands")
        return
    try:
        if act == "returned" and state == "CLOSED":
            code, out = run(
                ["gh", "issue", "reopen", str(number),
                 "--repo", repo])
            if code != 0:
                refused.append(
                    f"{subject}: the reopen was"
                    f" refused: {out or 'no answer'}")
                return
        if act == "closed" and state == "OPEN":
            code, out = run(
                ["gh", "issue", "close", str(number),
                 "--repo", repo, "--comment", text])
        else:
            code, out = run(
                ["gh", "issue", "comment", str(number),
                 "--repo", repo, "--body", text])
    except Exception as exc:
        refused.append(
            f"{subject}: the platform act could not"
            f" be run: {exc}")
        return
    if code != 0 or not out.startswith("http"):
        refused.append(
            f"{subject}: the assignment's platform"
            f" act was refused: {out or 'no answer'}")
        return
    address = out.splitlines()[0]
    record_assignment(
        db, entry_id, issue_id, repository_id, act,
        address=address)
    db.commit()
    assigned.append((subject, act, address))


def assign_standing(db, run=None,
                    repository_id: int | None = None):
    """The assignment crank: every standing
    candidate assigned once, in the derivation's
    order — the consumer's cycle and a desk's hand
    through the command drive this same act, each
    with its own runner. Returns (assigned,
    refused): the assignments landed, each with
    its subject, act, and address; and the refusals
    named, each leaving its entry unassigned for
    the next crank."""
    run = run or _run
    rows = verification_assignments.unassigned(
        db, repository_id)
    db.commit()
    assigned: list = []
    refused: list = []
    for row in rows:
        _assign_one(db, run, row, assigned, refused)
    return assigned, refused
