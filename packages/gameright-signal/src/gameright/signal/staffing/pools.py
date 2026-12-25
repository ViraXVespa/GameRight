from __future__ import annotations
import re
from dataclasses import dataclass, field
from ..conventions import POSTURE_LABELS, WAIT_LABELS
from ..envelope import Event, make_event
from ..sources import IssueRecord


#: The hold's default, in seconds (the stated form stands in
#: this module's docstring; a pool's record may override it).
DEFAULT_HOLD_SECONDS = 600.0


#: The firing's journal event type and signal kind — one name
#: for both, in the family's dotted form.
KIND = "staffing.understaffed"


_START_TYPES = {"worker": ("worker.started",), "gpu": ("gpu.job_started",)}


_END_TYPES = {
    "worker": ("worker.finished", "worker.departed"),
    "gpu": ("gpu.job_finished", "gpu.job_failed"),
}


_REF_RE = re.compile(r"([^#\s]+)#(\d+)\s*$")


_AGENT_RE = re.compile(r"(?im)^Agent:\s*(.+?)\s*$")


@dataclass
class Pool:
    """One pool's declaration, as read from the record."""

    name: str
    desk: str
    repos: tuple[str, ...]
    order: int
    hold_seconds: float = DEFAULT_HOLD_SECONDS
    member: str = "worker"  # worker | gpu

    def record_dict(self) -> dict:
        return {
            "name": self.name, "desk": self.desk, "repos": list(self.repos),
            "order": self.order, "hold_seconds": self.hold_seconds,
            "member": self.member,
        }


def parse_pools(record) -> list[Pool]:
    """Read the pools record. A malformed record raises, naming
    the defect — the evaluation refuses rather than guesses."""
    if not isinstance(record, list) or not record:
        raise ValueError("the pools record is not a non-empty list of pool declarations")
    pools: list[Pool] = []
    seen: set[str] = set()
    for idx, entry in enumerate(record):
        if not isinstance(entry, dict):
            raise ValueError(f"pool declaration {idx} is not an object")
        name = str(entry.get("name") or "").strip()
        desk = str(entry.get("desk") or "").strip()
        repos = entry.get("repos") or []
        order = entry.get("order")
        member = str(entry.get("member") or "worker").strip()
        if not name:
            raise ValueError(f"pool declaration {idx} names no pool")
        if name in seen:
            raise ValueError(f"pool {name!r} is declared twice")
        if not desk:
            raise ValueError(f"pool {name!r} names no owning desk")
        if not isinstance(repos, list) or not repos or not all(isinstance(r, str) and "/" in r for r in repos):
            raise ValueError(f"pool {name!r} names no boards (repos as owner/name)")
        if not isinstance(order, int) or isinstance(order, bool) or order < 1:
            raise ValueError(f"pool {name!r} carries no standing order (a positive integer)")
        if member not in _START_TYPES:
            raise ValueError(f"pool {name!r} declares member {member!r} — worker or gpu are the stated kinds")
        hold = entry.get("hold_seconds", DEFAULT_HOLD_SECONDS)
        if not isinstance(hold, (int, float)) or isinstance(hold, bool) or hold < 0:
            raise ValueError(f"pool {name!r} carries a hold that is not a non-negative number of seconds")
        seen.add(name)
        pools.append(Pool(name=name, desk=desk, repos=tuple(repos), order=order,
                          hold_seconds=float(hold), member=member))
    return pools


def _norm_ref(text: str) -> tuple[str, int] | None:
    """Normalize an issue reference (``DepthDriver#2340``,
    ``ViraXVespa/GameRight#957``) to (repo short name, number)."""
    match = _REF_RE.search(str(text or "").strip())
    if not match:
        return None
    return (match.group(1).split("/")[-1].lower(), int(match.group(2)))


def _issue_key(repo: str, number: int) -> tuple[str, int]:
    return (repo.split("/")[-1].lower(), number)


def open_members(events: list[Event], pool: Pool) -> dict[str, dict]:
    """Fold the journal's events into the pool's open set:
    member id → the started event's evidence (its issue ref,
    and its read-only standing where the start states one).
    Attribution is the started event's ``sub_contact`` naming
    the pool's desk; an end event removes by member id whatever
    desk it carries, as the lifecycle's other half."""
    starts = _START_TYPES[pool.member]
    ends = _END_TYPES[pool.member]
    open_set: dict[str, dict] = {}
    for event in events:
        if event.type in starts:
            if pool.member == "gpu":
                member = str(event.refs.get("job_id") or "")
            else:
                member = event.worker or ""
            if not member or event.sub_contact != pool.desk:
                continue
            ref = event.refs.get("issue_ref") or event.refs.get("issue") or ""
            open_set[member] = {
                "issue_ref": str(ref), "started_at": event.occurred_at,
                # The read-only class (#1453) is a worker
                # lifecycle form; a gpu pool's members are
                # queue jobs and carry no such standing.
                "readonly": bool(event.refs.get("readonly"))
                if pool.member == "worker" else False,
            }
        elif event.type in ends:
            if pool.member == "gpu":
                member = str(event.refs.get("job_id") or "")
            else:
                member = event.worker or ""
            if member:
                open_set.pop(member, None)
    return open_set


def _agent_of(body: str) -> str:
    match = _AGENT_RE.search(body or "")
    return match.group(1).strip() if match else ""


def issue_claimed(issue: IssueRecord, form: str = "comment") -> bool:
    """Claimed, in the board's own grammar: the ``claimed``
    label standing, or a live §3 claim in the comments — a
    comment opening ``/claim`` whose ``Agent:`` line's hold no
    later ``/release`` from the same agent has ended. On an
    assignment-form board (issue #1460) the grammar is the
    assignment field itself: an assignee standing is the
    hold, and who holds it is the journal's fact, not this
    reader's."""
    if form == "assignment":
        return bool(issue.assignees)
    if "claimed" in issue.labels:
        return True
    holds: set[str] = set()
    for comment in sorted(issue.comments, key=lambda c: c.created_at):
        lines = [ln.strip() for ln in (comment.body or "").splitlines() if ln.strip()]
        if not lines:
            continue
        if lines[0] == "/claim":
            agent = _agent_of(comment.body)
            if agent:
                holds.add(agent)
        elif lines[0] == "/release":
            holds.discard(_agent_of(comment.body))
    return bool(holds)


def buildable_heads(
    github,
    pool: Pool,
    staffed: set[tuple[str, int]],
    claim_boards: dict | None = None,
) -> list[IssueRecord]:
    """The pool's buildable heads standing unstaffed, in board
    order: open, no wait label, no posture label, unclaimed,
    and not stated by an open worker's ref. Each repo's claimed read follows
    the deployment's declared claim form for that board
    (issue #1460): an assignment-form board reads its
    assignment fields; any other board reads the standing
    label/comment union."""
    forms = claim_boards or {}
    heads: list[IssueRecord] = []
    for repo in pool.repos:
        for issue in github.issues(repo):
            if issue.state != "open":
                continue
            if any(label in WAIT_LABELS for label in issue.labels):
                continue
            if any(label in POSTURE_LABELS for label in issue.labels):
                continue
            if _issue_key(issue.repo, issue.number) in staffed:
                continue
            if issue_claimed(issue, forms.get(repo, "comment")):
                continue
            heads.append(issue)
    return heads
