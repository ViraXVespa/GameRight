"""Reads the landing closing's plan consumes (issues #1526
and #1529): the Prove summary, the checks account, a
partial-landing declaration, and the claim release a
close carries.

Split from ``landingclose`` at the file cap. The plan
itself stays there; these are the reads it asks for.
The checks account is the watcher's settled set
(``watchverdict``'s green conclusions): a check that
started after the merge — the tag, in the specimens —
is not part of that set. Where the watcher's own set
cannot settle, the account names the check and why.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from gameright.core.statusclaimboard import ACTIVE_LABEL, CLAIM_LABEL
from gameright.core.statusclaims import (
    parse_claim_record, parse_release_record)
from gameright.core.statusclaimtext import release_block
from gameright.core.watchverdict import GREEN_CONCLUSIONS

_PROVE_HEAD = re.compile(r"^(?:prove|proof)\b", re.IGNORECASE)
# A deliberate partial declaration, one standalone line,
# the Refs line's shape: the landing is partial for this
# issue, and the words after the dash are the remainder.
# Prose is not this line. A sentence that mentions a
# remainder does not match.
_PARTIAL_LINE = re.compile(
    r"^Partial:\s+#(\d+)\s+[\u2014\u2013-]\s+(\S.*?)\s*$")

#: Issue actions on which a standing claim ends. A
#: partial landing leaves the issue open, so its claim
#: stays; an act that already stood down has nothing
#: left to release.
RELEASE_ACTIONS = frozenset({"close", "record-only"})


def prove_summary(body: str | None) -> str | None:
    """The Prove summary the PR's body carries, lifted
    whole: the paragraph that opens with the word
    Prove or Proof (the body's own summary section, in
    either of its standing words — the summary stands
    as prose in the body before merge, reviewable with
    the work), or the section under such a heading.
    Absent, returns None — the record names the
    absence; a summary is never invented."""
    if not isinstance(body, str) or not body.strip():
        return None
    paragraphs = re.split(r"\n\s*\n", body)
    for para in paragraphs:
        text = para.strip()
        if not text:
            continue
        if text.startswith("#"):
            head = text.lstrip("#").strip()
            if _PROVE_HEAD.match(head):
                return text
            continue
        first = text.split("\n", 1)[0].strip().lstrip("*").strip()
        if _PROVE_HEAD.match(first):
            return text
    return None


def _started_after(run: dict, merged_at: str) -> bool:
    started = run.get("started_at")
    return isinstance(started, str) and started > merged_at


def _latest_runs(runs: list, merged_at: object) -> dict[str, dict]:
    """Latest run per name. When ``merged_at`` is given,
    a run that started after the merge is not in the
    watcher's settled set and is dropped before the
    latest-per-name pick, so a post-merge re-run cannot
    hide the run the watcher settled."""
    chosen = runs
    if isinstance(merged_at, str) and merged_at:
        chosen = [r for r in runs if not _started_after(r, merged_at)]
    latest: dict[str, dict] = {}
    for run in chosen:
        if not isinstance(run, dict) or not run.get("name"):
            continue
        name = str(run["name"])
        prior = latest.get(name)
        if prior is None or str(run.get("started_at") or "") >= \
                str(prior.get("started_at") or ""):
            latest[name] = run
    return latest


def _unsettled_why(name: str, run: dict) -> str:
    status = run.get("status") or "no status"
    conclusion = run.get("conclusion")
    if conclusion is not None and status != "completed":
        return (f"{name} (a conclusion stands while its "
                f"status is {status})")
    return f"{name} (status {status}, not completed)"


def checks_account(checks_payload: object, merged_at: object = None) -> str:
    """The check account the receipt carries.

    With no ``merged_at``, this is the merged head's
    whole read (the historical summary). With the
    merge's timestamp, runs that started after the
    merge are outside the watcher's settled set. An
    unsettled run in that set is named with why it
    did not settle."""
    if not isinstance(checks_payload, dict) or not isinstance(
            checks_payload.get("check_runs"), list):
        return ("the check-runs read for the merged head could "
                "not be taken — its checks stand unsettled")
    latest = _latest_runs(checks_payload["check_runs"], merged_at)
    if not latest:
        return "no check runs stand on the merged head's read"
    unsettled = [n for n, r in latest.items()
                 if r.get("status") != "completed"]
    failing = [n for n, r in latest.items()
               if r.get("status") == "completed"
               and r.get("conclusion") not in GREEN_CONCLUSIONS]
    total = len(latest)
    if unsettled:
        named = ", ".join(
            _unsettled_why(n, latest[n]) for n in sorted(unsettled))
        return (f"{total} checks on the merged head, "
                f"{len(unsettled)} not settled on the read "
                f"({named}) — unsettled")
    if failing:
        return (f"{total} checks on the merged head, settled, "
                f"{len(failing)} not green "
                f"({', '.join(sorted(failing))})")
    return f"{total} checks on the merged head, all settled green"


def checks_summary(checks_payload: object) -> str:
    """The merged head's checks as the watcher read
    them, over the whole read handed in. The receipt
    uses ``checks_account`` with the merge time so a
    post-merge check is not counted into the
    watcher's set."""
    return checks_account(checks_payload, None)


def partial_map(body: object) -> dict[int, str]:
    """Issue number to remainder, from standalone
    ``Partial: #N — remainder`` lines. The first line
    for a number wins. A prose mention yields nothing."""
    found: dict[int, str] = {}
    if not isinstance(body, str):
        return found
    for line in body.splitlines():
        match = _PARTIAL_LINE.match(line.strip())
        if not match:
            continue
        number = int(match.group(1))
        if number not in found:
            found[number] = match.group(2).strip()
    return found


def partial_remainder(pr_payload: object, number: int) -> str:
    """The remainder the PR's record declares for
    ``number``, or "" when the record does not declare
    this landing partial for it."""
    if not isinstance(pr_payload, dict):
        return ""
    return partial_map(pr_payload.get("body")).get(int(number), "")


def standing_holders(bodies: list) -> list[str]:
    """Agents with a live claim in these comment bodies,
    in the order their claims stand. The agent string is
    the ledger's own read of the ``Agent:`` line
    (``parse_claim_record``), byte-exact. A later release
    by that same agent ends the hold."""
    holders: list[str] = []
    for body in bodies or []:
        claim = parse_claim_record(body)
        if isinstance(claim, dict) and "agent" in claim \
                and "malformed" not in claim:
            if claim["agent"] not in holders:
                holders.append(claim["agent"])
        released = parse_release_record(body)
        if isinstance(released, dict) and "agent" in released \
                and "malformed" not in released:
            holders = [h for h in holders if h != released["agent"]]
    return holders


@dataclass
class ClaimRelease:
    """One claim the close ends. ``agent`` is the holder
    as the claim record states it. On the comment form
    the performer posts ``release_comment`` and removes
    ``labels``. On the assignment form the assignment
    field is cleared and no comment and no label move
    stand — the journal event is that form's record."""

    number: int
    agent: str
    form: str
    labels: tuple[str, ...] = ()


def release_comment(agent: str, date_text: str) -> str:
    """The standing release block, composed by the
    ledger's own writer, holder byte-exact."""
    return release_block(agent, date_text)


def releases_for(issues, claim_comments: dict | None,
                 claims_form: str,
                 assignment_holders: dict | None) -> list[ClaimRelease]:
    """The releases a closing plan carries. Only an
    issue the plan is closing (or recording on an
    issue that already stands closed) releases. The
    comment form is the board's default; an assignment
    board names its holders from the journal read the
    caller gathered."""
    found: list[ClaimRelease] = []
    form = claims_form or "comment"
    comments = claim_comments or {}
    assigned = assignment_holders or {}
    for issue in issues:
        if issue.action not in RELEASE_ACTIONS:
            continue
        if form == "assignment":
            agent = assigned.get(issue.number) or ""
            if agent:
                found.append(ClaimRelease(
                    number=issue.number, agent=agent,
                    form="assignment", labels=()))
            continue
        for agent in standing_holders(comments.get(issue.number) or []):
            found.append(ClaimRelease(
                number=issue.number, agent=agent, form="comment",
                labels=(CLAIM_LABEL, ACTIVE_LABEL)))
    return found
