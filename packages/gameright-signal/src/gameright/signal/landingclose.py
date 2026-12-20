"""The landing closing (issue #1500): the four
closing acts' judgment, pure.

The Author's ruling (2026-12-19): "That closing
should be done automatically on PR merge." A
landing's tail — close the issue, pick up the
worktree and branch, append the receipt, post the
landing record — was a seat's after-the-fact
session, and it could wedge: GR #1425's seat merged
its PR and wedged in exactly that tail. Every act
is derivable from the merge event and the PR's own
record, so the judgment stands here, pure, and the
board router — the merge event's standing consumer,
carrying the landing wake (GR #1503) in the same
pass — performs the acts. No tail, no seat, nothing
to wedge. The
composed texts (the record, the receipt) stand in
``landingrecord``; this module judges:

- **The plan.** Which issues a merged PR closes is
  read from its own record, in two readings in
  order. The first is the deliberate form — the
  standalone ``Refs`` line and the closing-keyword
  references, by the landing receipt's standing
  reading (``statusprcompose.referenced_issues``).
  Where the record carries no such reference, the
  second reading takes the references its **title**
  names: a title names the PR's own work (the
  specimen stands on GR #1425 — PR #1485 carries
  no Refs line, and its title's "(GR #1425)" is
  the record's own name for the work), while prose
  mentions the world and is never a closing key,
  because a closing is an act and an act keys on a
  deliberate reference. A PR naming no issue under
  either reading closes nothing; a PR not merged
  closes nothing. Per named issue: already
  carrying this merge's closing record (the marker
  below) stands the act down; closed without a
  record still earns the record, the receipt and
  the pickup; open earns all four acts.
- **The marker.** The closing record carries an
  HTML-comment marker keyed on the merge commit;
  a later pass finds its own marker and stands down.
- **The pickup.** The merging PR's head branch and
  its worktree, judged by the landing-completeness
  judgment (``landingcheck.judge_scraps``,
  GR #1329) at zero grace: the merge event is the
  verification the grace presumed. A refused sweep
  is named; GR #1329's net stands behind it.

The caller gathers the reads, performs the acts,
and posts what ``landingrecord`` composes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from gameright.core.statusprcompose import referenced_issues

from .landingcheck import MERGED, ScrapRecord, judge_scraps

# The closing record's marker: an HTML comment, present
# in the comment's API body and invisible in its render,
# keying the closing's idempotence on the merge it
# closed. A second pass over the same merge finds its
# own marker and stands down.
MARKER_FORM = "<!-- landing-close: {repo}#{pr} {sha} -->"


def marker(repo: str, pr: int, merge_sha: str) -> str:
    return MARKER_FORM.format(repo=repo, pr=pr, sha=merge_sha)


def has_marker(bodies: list, repo: str, pr: int,
               merge_sha: str) -> bool:
    """Whether any of an issue's standing comments
    carries this merge's closing marker — the closing's
    idempotence read, taken on the issue's own face."""
    needle = marker(repo, pr, merge_sha)
    return any(needle in (body or "") for body in bodies)


_PROVE_HEAD = re.compile(r"^(?:prove|proof)\b", re.IGNORECASE)
_TITLE_REF = re.compile(r"#(\d+)")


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


def checks_summary(checks_payload: object) -> str:
    """The merged head's checks as the watcher read
    them: a settled summary over the check-runs read,
    latest run per check name. A read that could not
    be taken, or runs not yet settled, name themselves
    unsettled — the summary concludes only what the
    read settles."""
    if not isinstance(checks_payload, dict) or not isinstance(
            checks_payload.get("check_runs"), list):
        return ("the check-runs read for the merged head could "
                "not be taken — its checks stand unsettled")
    latest: dict[str, dict] = {}
    for run in checks_payload["check_runs"]:
        if not isinstance(run, dict) or not run.get("name"):
            continue
        name = str(run["name"])
        prior = latest.get(name)
        if prior is None or str(run.get("started_at") or "") >= \
                str(prior.get("started_at") or ""):
            latest[name] = run
    if not latest:
        return "no check runs stand on the merged head's read"
    unsettled = [n for n, r in latest.items()
                 if r.get("status") != "completed"]
    failing = [n for n, r in latest.items()
               if r.get("status") == "completed"
               and r.get("conclusion") not in
               ("success", "neutral", "skipped")]
    total = len(latest)
    if unsettled:
        return (f"{total} checks on the merged head, "
                f"{len(unsettled)} not settled on the read "
                f"({', '.join(sorted(unsettled))}) — unsettled")
    if failing:
        return (f"{total} checks on the merged head, settled, "
                f"{len(failing)} not green "
                f"({', '.join(sorted(failing))})")
    return f"{total} checks on the merged head, all settled green"


@dataclass
class IssueClosing:
    """One named issue's closing judgment."""

    number: int
    action: str  # "close" | "record-only" | "already"
    reason: str


@dataclass
class ClosingPlan:
    """The closing's judgment over one merged PR's
    record: the acts to perform, per issue, or the
    stand-down and its reason."""

    action: str  # "run" | "no-refs" | "not-merged"
    reason: str
    issues: list[IssueClosing] = field(default_factory=list)


def closing_refs(pr_payload: dict) -> tuple[list[int], str]:
    """The issues a PR's record names, under the two
    readings in their order (the module's head states
    the weighing): the Refs-line reading first, the
    title's references where the record carries no
    Refs-line reference. Returns the numbers and the
    reading that named them."""
    refs = referenced_issues(pr_payload)
    if refs:
        return refs, "its Refs line"
    title = pr_payload.get("title")
    own = pr_payload.get("number")
    if isinstance(title, str):
        found = [int(n) for n in _TITLE_REF.findall(title)
                 if int(n) != own]
        if found:
            return found, ("its title, its record carrying "
                           "no Refs line")
    return [], "no reading"


def plan_closing(repo: str, pr_payload: object,
                 issue_states: dict[int, str],
                 marked: set[int]) -> ClosingPlan:
    """Judge the closing from the reads handed in: the
    PR's payload (REST shape), each named issue's state
    as read, and the issues already carrying this
    merge's marker. Pure: the same reads always yield
    the same plan."""
    if not isinstance(pr_payload, dict) or \
            not pr_payload.get("merged_at"):
        return ClosingPlan(
            "not-merged", "the PR's record carries no merge — "
            "a closing runs on a merge event, and this read "
            "is not one")
    refs, named_by = closing_refs(pr_payload)
    if not refs:
        return ClosingPlan(
            "no-refs", "the PR's record names no issue — no "
            "Refs line, no closing reference, none in its "
            "title — so the closing has no issue to close "
            "toward")
    issues: list[IssueClosing] = []
    for number in refs:
        if number in marked:
            issues.append(IssueClosing(
                number, "already",
                "this merge's closing record already stands "
                "on the issue — the closing stands down"))
        elif issue_states.get(number) == "closed":
            issues.append(IssueClosing(
                number, "record-only",
                "the issue already stands closed, without "
                "this merge's record — the record, the "
                "receipt and the pickup still run"))
        else:
            issues.append(IssueClosing(
                number, "close",
                f"the issue stands open and the PR's record "
                f"names it by {named_by} — the closing runs "
                f"whole"))
    return ClosingPlan(
        "run", f"the merge names its issues by {named_by}",
        issues)


def pickup_disposition(repo: str, clone: str,
                       worktree: str | None, branch: str | None,
                       pr: int, merged_at: float | None,
                       now: float):
    """The pickup's judgment over the merging PR's head
    branch and its worktree, by the landing-completeness
    judgment at zero grace. Returns the standing
    Disposition (sweep or named, with its reason)."""
    record = ScrapRecord(
        repo=repo, clone=clone, worktree=worktree,
        branch=branch, pr=pr, pr_state=MERGED,
        merged_at=merged_at)
    return judge_scraps([record], now, 0.0)[0]
