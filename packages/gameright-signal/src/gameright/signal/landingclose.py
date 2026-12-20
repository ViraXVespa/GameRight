"""The landing closing (issue #1500): the four closing
acts' derivation, pure.

The Author's ruling (2026-12-19): "That closing should
be done automatically on PR merge." Until this build,
a landing's tail — close the issue, pick up the
worktree and branch, append the receipt, post the
landing record — was a seat's after-the-fact session,
and it could wedge: GR #1425's seat merged its PR and
wedged in exactly that tail, leaving the issue open,
the worktree standing, no receipt, no record. Every
act in the tail is derivable from the merge event and
the PR's own record, so the derivation stands here,
pure, and the deployment's board router — the merge
event's standing consumer, which already carries the
landing wake (GR #1503) in the same pass — performs
the acts in that pass. No tail, no seat, nothing to
wedge.

The derivations, one per act:

- **The plan.** Which issues a merged PR closes is
  read from its own record, in two readings in order.
  The first is the deliberate form — the standalone
  ``Refs`` line and the closing-keyword references,
  by the landing receipt's standing reading
  (``statusprcompose.referenced_issues``). Where the
  record carries no such reference, the second
  reading takes the references its **title** names:
  a title names the PR's own work (the specimen
  stands on GR #1425 — its PR #1485 carries no Refs
  line, and its title's "(GR #1425)" is the record's
  own name for the work), while prose mentions the
  world — kin, blockers, history — and is never a
  closing key, because a closing is an act and an
  act keys on a deliberate reference. A PR that
  names no issue under either reading closes
  nothing; a PR not merged closes nothing. Per
  named issue: already carrying
  this merge's closing record (the marker below)
  stands the whole act down for that issue; closed
  without a record still earns the record, the
  receipt and the pickup; open earns all four acts.
- **The record.** Composed from the PR's own record —
  the landing receipt's composition
  (``statusprcompose.assemble``: the PR's link, its
  merge state and commit, the watcher's verdict over
  its reads, its issues' closure states, its branch's
  standing) — plus the one prose element the build's
  form moves into the PR body before merge, the Prove
  summary, lifted from the body and quoted as itself,
  plus the closing's own acts as performed. A fact no
  read could settle is named unsettled, never
  smoothed, in the receipt composition's own form.
- **The receipt.** The ledger's bullet, derived from
  the board's record of the merge: the PR's number,
  its merge sha, the issue its Refs line names, its
  title and Prove summary as its substance, its
  merged-at, and its checks as the watcher read them
  (the settled summary over the merged head's
  check-runs read). The hand-appended line retires;
  the ledger's form stands, and the receipts-check
  gate reads the derived line as it reads any line —
  its claims are the board's by construction.
- **The pickup.** The merging PR's head branch and
  its worktree, judged by the landing-completeness
  judgment (``landingcheck.judge_scraps``, GR #1329)
  at zero grace: the merge event is the verification
  the grace presumed a seat's own pickup might still
  be performing. A sweep the discipline refuses (a
  dirty or locked worktree, a branch git will not
  delete) is named in the record as the open item,
  and GR #1329's net stands behind the refusal on its
  own cycle.

The claim release is not a fifth act: closure
dissolves the claim in the claims ledger, and a
seat's release under this form is a verification of
that dissolution.

This module holds the derivation and the judgment,
pure: the caller (the deployment's board router)
gathers the reads, performs the acts, and posts what
this module composes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from gameright.core.statusprcompose import assemble, referenced_issues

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


@dataclass
class Acts:
    """The closing's acts as performed, handed to the
    record's composition in the performer's own words:
    each act's outcome, stated once, as it stands."""

    pickup: str
    receipt: str
    close: str
    successor: str | None = None


def derive_record(repo: str, pr_payload: dict,
                  checks_payload: dict | None,
                  checks_note: str | None,
                  issue_reads: dict,
                  branch: tuple[str, str],
                  acts: Acts) -> str:
    """The landing record posted to the issue the PR
    closes, composed from the PR's own record: the
    landing receipt's composition over the reads, the
    Prove summary lifted from the PR's body, and the
    closing's acts as performed. Posted last among the
    acts, so every line states a performed fact."""
    number = int(pr_payload.get("number") or 0)
    receipt = assemble(repo, number, pr_payload, checks_payload,
                       checks_note, issue_reads, branch)
    lines = ["## Landing record — derived by the closing "
             "automation (GR #1500)", ""]
    lines.extend(receipt.lines)
    lines.append("")
    lines.append("## Prove (from the PR's own record)")
    summary = prove_summary(pr_payload.get("body"))
    if summary is None:
        lines.append("The PR's body carries no Prove summary — "
                     "the absence stands named, not filled.")
    else:
        lines.append(summary)
    lines.append("")
    lines.append("## The closing's acts")
    lines.append(f"- Pickup: {acts.pickup}")
    lines.append(f"- Receipt: {acts.receipt}")
    if acts.successor:
        lines.append(f"- Successor: {acts.successor}")
    lines.append(f"- Close: {acts.close}")
    lines.append("")
    lines.append(marker(repo, number,
                        str(pr_payload.get("merge_commit_sha")
                            or "")))
    return "\n".join(lines)


def derive_receipt(repo: str, pr_payload: dict,
                   checks_payload: object) -> str:
    """The receipts ledger's bullet for this merge,
    derived from the board's record: the PR's number
    and merge sha, the first issue its record names,
    its title and Prove summary as the substance, its
    merged-at, and its checks as the watcher read
    them. One line, in the ledger's standing form."""
    number = int(pr_payload.get("number") or 0)
    sha = str(pr_payload.get("merge_commit_sha") or "")[:8]
    refs, _named_by = closing_refs(pr_payload)
    issue = f"GR #{refs[0]}" if refs else "no issue named"
    title = str(pr_payload.get("title") or "").strip()
    parts = [f"- PR #{number} (merge {sha}) — {issue}: {title}."]
    summary = prove_summary(pr_payload.get("body"))
    if summary is not None:
        flat = " ".join(summary.split())
        parts.append(flat)
    parts.append(f"Merged {pr_payload.get('merged_at')}; "
                 f"{checks_summary(checks_payload)}.")
    return " ".join(parts)
