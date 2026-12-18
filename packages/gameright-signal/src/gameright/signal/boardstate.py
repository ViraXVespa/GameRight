"""The board-state reconciler (issue #1140): triage labels and
links maintained by a mechanism, not by attention.

Triage state on a board decays by two deterministic paths.
**Discharge decay:** an issue closes, and nothing re-reads its
dependents — `blocked` labels outlive their bars (#1052's label
outlived #1051's closure; #1091's the same day). **Intake
decay:** a filing leaves its desk's hand without its state
whenever the filing act is the only act (#1123/#1124/#1128/
#1135 filed with no labels and no staging on their faces).
The cost is not tidiness: the pool-staffing signal (staffing.py)
reads the board's staging terms to name buildable heads, so a
stale `blocked` hides buildable work from the house's own
staffing mechanism. This module is the mechanism half of the
cure: a pure function of a board read that computes the
reconcile set and the flag set. An agent is woken only on the
flagged residue.

The board read, per open issue: its labels, its face (body and
comments), its created-at, and its native blocked-by links with
each blocker's state, read through GitHub's issue-dependencies
API. Native links on this board are same-repo; a blocker is
denominated by its number in the issue's own repo. The read is
the staffing signal's board in the same terms — the wait labels
are ``conventions.WAIT_LABELS``, and a wait is carried the way
the lost-waits census (census.py) denominates it — so this
reconciler's notion of buildable and the staffing signal's
agree by construction.

**What counts as a bar named on the face.** A face names a bar
when its text — waits declared about *other* issues blanked
first — carries a wait declaration in the board's own forms.
The blanking is the elsewhere discipline the census
denominates, in this module's narrower form: only a wait
declared with another issue as its subject ("#501 is blocked
by #499") is blanked. The canonical object form — "blocked by
#N" — is the issue's own bar and is never blanked.

- an **issue bar**: ``blocked by #N`` or ``gated by #N``;
- a **non-issue bar**: ``blocked by`` / ``gated by`` not
  followed by a reference, ``blocked on``, ``waiting on/for``,
  ``waits on``, ``held for``, ``halted under``, ``stands
  halted``, ``awaiting (a) verdict``, ``needs a design
  decision``, ``the operative bar``, or a ``Bar:`` field line.

A bare ``#N`` reference in prose is not a named bar (#1052's
face references many issues and names no wait). Prose staging
("staged behind the release step") is not a wait declaration
(#1135 at filing named no bar, and the audit read it the same
way).

**The certain case** — the reconcile set. Every condition is
required; anything short of certainty falls to a flag, never
to an autocorrect. An open issue labelled `blocked`, with
`blocked` its only wait label, whose native blockers were
read, number at least one, and are all closed, and whose face
names no bar beyond those blockers themselves: its bar has
discharged and nothing else stands. The act removes the
`blocked` label and records itself on the face.

**The flag set** — judgment cases, denominated by form:

- ``blocked-unnamed``: `blocked`, links read and empty, no bar
  named on the face (the #1135-at-filing form).
- ``spent-link``: blockers all closed, but the face names
  another bar — another issue, a non-issue bar, or another
  wait label standing — so the link is spent and the stated
  bar has moved on (the #941 form).
- ``untriaged-filing``: an open filing older than the grace
  window carrying no triage state — no label of any kind and
  no native link.

The grace window is denominated at 24 hours
(``DEFAULT_GRACE_SECONDS``): a filing is staged in the filing
act or within the working day under the desk's intake
discipline; a full day with no state is decay, not an
in-flight filing. A caller may denominate its own window.

A blocked issue whose links could not be read is **not
judged**: it is counted among the skipped readings, never
reconciled and never flagged on a guess. A blocked issue with
any blocker still open stands. A blocked issue with no links
whose face names its bar stands — a carried wait in the
board's own terms (the #941 form after the desk's cure).

**Compute and apply are separate, denominated acts.** This
module computes; the command (commands.py) reports the plan by
default and applies it only under ``--apply``: the reconcile
set's label removals and act records, and the flags posted on
their faces. Each flag carries a fingerprint of the state it
was computed from, carried in a marker comment on the flag
itself; an apply run does not re-post a flag whose fingerprint
already stands on the face, so a cadence can re-run without
spamming faces — a changed state yields a new fingerprint and
a new flag. The wake sources (issue-close events, a cadence)
are the deployment's concern; the core is woken, it does not
watch. The apply hand is a two-method protocol (remove a
label, post a comment) so the whole act is testable against a
fixture board.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from .conventions import WAIT_LABELS, parse_fields

#: The grace window's denomination (this module's docstring).
DEFAULT_GRACE_SECONDS = 24 * 3600.0

FLAG_BLOCKED_UNNAMED = "blocked-unnamed"
FLAG_SPENT_LINK = "spent-link"
FLAG_UNTRIAGED_FILING = "untriaged-filing"

#: A wait declared with another issue as its subject — the
#: elsewhere form the bar reading blanks (this module's
#: docstring denominates the boundary).
_ELSEWHERE_RE = re.compile(
    r"(?i)#(\d+)\b[^.\n]{0,80}?\b(blocked\s+by|waiting\s+(?:on|for)|waits\s+on|held\s+for|gated\s+by)\b")

_ISSUE_BAR_RES = (
    re.compile(r"(?i)\bblocked[\s-]by\s+#(\d+)"),
    re.compile(r"(?i)\bgated\s+by\s+#(\d+)"),
)
_OTHER_BAR_RES = (
    re.compile(r"(?i)\bblocked\s+by\s+(?!#)"),
    re.compile(r"(?i)\bgated\s+by\s+(?!#)"),
    re.compile(r"(?i)\bblocked\s+on\b"),
    re.compile(r"(?i)\bwaiting\s+(on|for)\b"),
    re.compile(r"(?i)\bwaits\s+on\b"),
    re.compile(r"(?i)\bheld\s+for\b"),
    re.compile(r"(?i)\bhalted\s+under\b"),
    re.compile(r"(?i)\bstands\s+halted\b"),
    re.compile(r"(?i)\bawaiting\s+(a\s+)?verdict\b"),
    re.compile(r"(?i)\bneeds\s+a\s+design\s+decision\b"),
    re.compile(r"(?i)\bdesign\s+decision\s+(is\s+)?(owed|needed|pending)\b"),
    re.compile(r"(?i)\boperative\s+bar\b"),
)


@dataclass
class BlockerRef:
    """One native blocked-by link: the blocker's number in the
    issue's own repo, and its state as read."""

    number: int
    state: str  # open | closed


@dataclass
class BoardIssue:
    """One open issue as the reconciler reads it. ``blocked_by``
    is None when the issue's links were not read — a different
    fact from an empty tuple (read, and none stand)."""

    repo: str
    number: int
    title: str = ""
    state: str = "open"
    labels: tuple[str, ...] = ()
    body: str = ""
    comments: tuple[str, ...] = ()
    created_at: float = 0.0
    blocked_by: tuple[BlockerRef, ...] | None = None

    @property
    def ref(self) -> str:
        return f"{self.repo}#{self.number}"

    def face_text(self) -> str:
        return "\n".join([self.body, *self.comments])


@dataclass
class ReconcileAct:
    issue: BoardIssue
    blockers: tuple[BlockerRef, ...]


@dataclass
class Flag:
    issue: BoardIssue
    form: str
    detail: str
    fingerprint: str


@dataclass
class BoardPlan:
    reconcile: list[ReconcileAct] = field(default_factory=list)
    flags: list[Flag] = field(default_factory=list)
    standing: list[BoardIssue] = field(default_factory=list)
    skipped: list[BoardIssue] = field(default_factory=list)


def named_bars(issue: BoardIssue, known: set[int]) -> tuple[set[int], bool]:
    """The bars the issue's face names, in the denomination of
    this module's docstring: the set of issue numbers declared
    as its bars, and whether a non-issue bar stands. Waits the
    face declares about other issues are blanked first (the
    elsewhere discipline this module denominates)."""
    text = issue.face_text()
    chars = list(text)
    for match in _ELSEWHERE_RE.finditer(text):
        if int(match.group(1)) != issue.number and int(match.group(1)) in known:
            for idx in range(match.start(), match.end()):
                if chars[idx] != "\n":
                    chars[idx] = " "
    text = "".join(chars)
    issue_bars: set[int] = set()
    for pattern in _ISSUE_BAR_RES:
        issue_bars.update(int(m.group(1)) for m in pattern.finditer(text))
    issue_bars.discard(issue.number)
    other = any(pattern.search(text) for pattern in _OTHER_BAR_RES)
    if not other:
        fields = parse_fields(text)
        other = bool(fields.get("bar") or fields.get("operative bar"))
    return issue_bars, other


def _fingerprint(issue: BoardIssue, form: str, issue_bars: set[int], other_bar: bool) -> str:
    blockers = ",".join(
        f"{b.number}:{b.state}" for b in sorted(issue.blocked_by or (), key=lambda b: b.number)
    )
    basis = "|".join([
        form,
        ",".join(sorted(issue.labels)),
        blockers,
        ",".join(str(n) for n in sorted(issue_bars)),
        "other-bar" if other_bar else "",
    ])
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]


def _flag(issue: BoardIssue, form: str, detail: str, issue_bars: set[int], other_bar: bool) -> Flag:
    return Flag(issue=issue, form=form, detail=detail,
                fingerprint=_fingerprint(issue, form, issue_bars, other_bar))


def _age_words(seconds: float) -> str:
    if seconds < 48 * 3600:
        return f"{seconds / 3600:.0f} hours"
    return f"{seconds / 86400:.0f} days"


def reconcile_board(issues: list[BoardIssue], now: float,
                    grace_seconds: float = DEFAULT_GRACE_SECONDS) -> BoardPlan:
    """Judge one board read. Pure: the same read and clock give
    the same plan. Open issues only are judged; a closed record
    in the read is not the reconciler's business."""
    plan = BoardPlan()
    known_by_repo: dict[str, set[int]] = {}
    for issue in issues:
        known_by_repo.setdefault(issue.repo, set()).add(issue.number)
    for issue in issues:
        if issue.state != "open":
            continue
        labels = set(issue.labels)
        if "blocked" in labels:
            if issue.blocked_by is None:
                plan.skipped.append(issue)
                continue
            blockers = issue.blocked_by
            issue_bars, other_bar = named_bars(issue, known_by_repo[issue.repo])
            other_labels = sorted(labels & (set(WAIT_LABELS) - {"blocked"}))
            if not blockers:
                if other_bar or issue_bars or other_labels:
                    plan.standing.append(issue)  # a carried wait: the face names its bar
                else:
                    plan.flags.append(_flag(
                        issue, FLAG_BLOCKED_UNNAMED,
                        "the `blocked` label stands with no native blocker and no bar "
                        "named on its face — the wait's object stands nowhere on the board",
                        issue_bars, other_bar))
                continue
            if any(b.state != "closed" for b in blockers):
                plan.standing.append(issue)  # a live bar stands
                continue
            extra = sorted(issue_bars - {b.number for b in blockers})
            if not extra and not other_bar and not other_labels:
                plan.reconcile.append(ReconcileAct(issue=issue, blockers=blockers))
                continue
            beyond = []
            if extra:
                beyond.append("the face names " + ", ".join(f"#{n}" for n in extra) + " as a bar")
            if other_bar:
                beyond.append("the face names a bar that is not an issue")
            if other_labels:
                beyond.append("the wait label(s) " + ", ".join(f"`{lbl}`" for lbl in other_labels) + " also stand")
            closed = ", ".join(f"#{b.number}" for b in blockers)
            plan.flags.append(_flag(
                issue, FLAG_SPENT_LINK,
                f"every native blocker is closed ({closed}), so the link is spent, but "
                + "; ".join(beyond) + " — the stated bar has moved on from the link",
                issue_bars, other_bar))
            continue
        if not labels:
            if issue.blocked_by is None:
                plan.skipped.append(issue)
                continue
            if not issue.blocked_by and now - issue.created_at > grace_seconds:
                plan.flags.append(_flag(
                    issue, FLAG_UNTRIAGED_FILING,
                    f"filed {_age_words(now - issue.created_at)} ago carrying no label "
                    "and no native link — no triage state stands on its face past the "
                    "grace window",
                    set(), False))
                continue
        plan.standing.append(issue)
    return plan


def reconcile_record(act: ReconcileAct) -> str:
    """The act's record, posted on the issue's face when the
    reconcile set is applied."""
    closed = ", ".join(f"#{b.number}" for b in act.blockers)
    return (
        "Board-state reconciler: the `blocked` label stood after its bar discharged — "
        f"every native blocker is closed ({closed}) and this face names no other bar. "
        "The label is removed; the issue stands buildable in the board's own terms. "
        "If another bar stands that this face does not name, restate it on the face "
        "and re-apply the label."
    )


def flag_marker(flag: Flag) -> str:
    return f"board-state-flag:{flag.form}:{flag.fingerprint}"


def flag_record(flag: Flag) -> str:
    """A flag's text, posted on the issue's face when the plan
    is applied. The marker comment carries the fingerprint the
    next apply run reads to leave a standing flag unrepeated."""
    return (
        f"Board-state reconciler — flag `{flag.form}`: {flag.detail}.\n\n"
        "Flagged for the desk's cure; the reconciler changes nothing here.\n"
        f"<!-- {flag_marker(flag)} -->"
    )


def flag_standing(issue: BoardIssue, flag: Flag) -> bool:
    """Whether this flag (same form, same fingerprint) already
    stands on the issue's face."""
    marker = flag_marker(flag)
    return any(marker in body for body in issue.comments)


def board_issue(record, blockers: tuple[BlockerRef, ...] | None) -> BoardIssue:
    """Assemble one BoardIssue from a sources.IssueRecord and
    its blocked-by read (None when the read failed)."""
    return BoardIssue(
        repo=record.repo, number=record.number, title=record.title,
        state=record.state, labels=tuple(record.labels), body=record.body or "",
        comments=tuple(c.body for c in record.comments),
        created_at=record.created_at, blocked_by=blockers,
    )


def read_board(github, blocked_by_of, repos: list[str]) -> list[BoardIssue]:
    """Assemble the board read: the open set from the GitHub
    source, each issue's native links from ``blocked_by_of``
    (a callable (repo, number) -> tuple[BlockerRef, ...], or
    None when that issue's links could not be read)."""
    issues: list[BoardIssue] = []
    for repo in repos:
        for record in github.issues(repo):
            if record.state != "open":
                continue
            issues.append(board_issue(record, blocked_by_of(repo, record.number)))
    return issues


def plan_lines(plan: BoardPlan) -> list[str]:
    """The plan in the house's report form: one line per act or
    flag, the standing and skipped readings counted."""
    lines: list[str] = []
    for act in plan.reconcile:
        closed = ", ".join(f"#{b.number}" for b in act.blockers)
        lines.append(
            f"RECONCILE {act.issue.ref} — the `blocked` label stands after its bar "
            f"discharged (blockers closed: {closed}; no other bar named on its face)")
    for flag in plan.flags:
        lines.append(f"FLAG {flag.issue.ref} [{flag.form}] — {flag.detail}")
    lines.append(
        f"{len(plan.standing)} standing, {len(plan.skipped)} skipped (links unread)")
    return lines


def apply_plan(plan: BoardPlan, hand) -> list[str]:
    """Apply a plan through a board hand — an object with
    ``remove_label(repo, number, label)`` and ``comment(repo,
    number, body)``. The reconcile set is acted; flags are
    posted unless their fingerprint already stands on the
    face. Returns the acts' report lines."""
    lines: list[str] = []
    for act in plan.reconcile:
        hand.remove_label(act.issue.repo, act.issue.number, "blocked")
        hand.comment(act.issue.repo, act.issue.number, reconcile_record(act))
        lines.append(f"applied: {act.issue.ref} — `blocked` removed, the act recorded on its face")
    for flag in plan.flags:
        if flag_standing(flag.issue, flag):
            lines.append(f"flag already standing: {flag.issue.ref} [{flag.form}]")
            continue
        hand.comment(flag.issue.repo, flag.issue.number, flag_record(flag))
        lines.append(f"flag posted: {flag.issue.ref} [{flag.form}]")
    return lines
