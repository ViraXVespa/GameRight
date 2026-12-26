from __future__ import annotations
from ..conventions import WAIT_LABELS, parse_fields
from .vocabulary import BlockerRef, BoardIssue, BoardPlan, DEFAULT_GRACE_SECONDS, DoorReading, FLAG_BLOCKED_UNNAMED, FLAG_SPENT_LINK, FLAG_UNTRIAGED_FILING, Flag, ReconcileAct, _age_words, _flag, named_bars
from .declarations import _declarations_pass
from .filing import _filing_pass
from .grouping import _grouping_pass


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
    _grouping_pass(issues, plan, now, grace_seconds)
    _filing_pass(issues, plan, now, grace_seconds)
    _declarations_pass(issues, plan, now, grace_seconds)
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


def board_issue(record, blockers: tuple[BlockerRef, ...] | None,
                parents: tuple[int, ...] | None = None,
                door_read: DoorReading | None = None) -> BoardIssue:
    """Assemble one BoardIssue from a sources.IssueRecord, its
    blocked-by read (None when the read failed), its
    parent read (None when the read was not made or failed —
    the grouping axis then claims no parentage evidence),
    and its door read (None when the read was not made —
    the grouping axis then judges no door fact)."""
    return BoardIssue(
        repo=record.repo, number=record.number, title=record.title,
        state=record.state, labels=tuple(record.labels), body=record.body or "",
        comments=tuple(c.body for c in record.comments),
        created_at=record.created_at, blocked_by=blockers,
        milestone=getattr(record, "milestone", "") or "",
        parent=parents,
        door_read=door_read,
    )


def read_board(github, blocked_by_of, repos: list[str], parent_of=None,
               door_of=None) -> list[BoardIssue]:
    """Assemble the board read: the open set from the GitHub
    source, each issue's native links from ``blocked_by_of``
    (a callable (repo, number) -> tuple[BlockerRef, ...], or
    None when that issue's links could not be read), and —
    when ``parent_of`` is given — each issue's parent from it
    (a callable (repo, number) -> tuple[int, ...], or None
    when that issue's parent could not be read). Without a
    parent read the grouping axis judges parentage nowhere.
    When ``door_of`` is given — a callable (repo, record) ->
    DoorReading, or None when that issue's door read could
    not be made — each issue carries its door read; without
    one the grouping axis judges door facts nowhere."""
    issues: list[BoardIssue] = []
    for repo in repos:
        for record in github.issues(repo):
            if record.state != "open":
                continue
            parents = parent_of(repo, record.number) if parent_of is not None else None
            door_read = door_of(repo, record) if door_of is not None else None
            issues.append(board_issue(
                record, blocked_by_of(repo, record.number), parents, door_read))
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
