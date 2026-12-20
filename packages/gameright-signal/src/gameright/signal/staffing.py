"""The pool-staffing signal (issue #1056): fire when the open
worker set stands below a pool's standing order while buildable
work for that pool stands unstaffed.

The failure this answers, in the Author's words (2026-12-17
15:43–15:47 CST): "Shouldn't we have like 10+ of those?" / "How
did this happen?" The house's live worker count fell to two in
mid-afternoon with full boards — the morning's programmes landed
in a cluster, their workers dissolved as designed, and nothing
re-staffed the buildable residue. The GPU lane has a signal for
exactly this shape (the smoke-fallback signal); worker staffing
had none, so the emptying waited for the Author to see it on the
page. This build is that signal, in the signal family's form.

The stated form — everything below is read from records; the
module states no pool, order, or board of its own:

- **Pools** come from the record: a list of pool declarations,
  each naming the pool, its owning desk, its boards (repos), its
  standing order (the minimum open workers the pool stands at —
  DepthDriver's CPU pool's "5+ workers until cleared" is an
  order of 5 in this form), its member kind (``worker`` — the
  default — or ``gpu``), and optionally its own hold. The record
  stands in the deployment's configuration (``staffing_pools``)
  or in a file the command names. A record that cannot be read,
  or a declaration missing a field the comparison needs, is a
  named defect that refuses the evaluation — a signal that
  cannot read its record does not guess about it.
- **The open set** is folded from the signaling journal, open
  lifecycles only — a finished worker does not count, per the
  standing rule. A worker pool folds ``worker.started`` /
  ``worker.finished`` by worker id — and ``worker.departed``
  (GR #1584): the store's own entry for a subscriber that
  disconnected without a graceful exit ends its lifecycle
  here as a finish does, so the set reads departures from
  the store's entries, not from absences. Attribution is
  to the pool whose desk the started event's ``sub_contact``
  names. A gpu
  pool folds ``gpu.job_started`` / ``gpu.job_finished`` /
  ``gpu.job_failed`` by the job id the events carry in their
  refs, attributed the same way. A journal read carrying dead
  letters refuses the evaluation: a torn lifecycle read could
  manufacture a gap that is not there.
- **The read-only class** (issue #1453) is the Author's
  standing policy (2026-12-10: "Update our worker policy so
  readonly workers don't count against the limits") in the
  comparison's own form. A worker whose started event
  carries the read-only standing in its refs — stated by
  the dispatching desk on the started emission, carried
  there by the runtime adapter from the worker record —
  stands in the pool's open set as a read-only member:
  present in the fold and named in the reading, and
  excluded from the counted set the order is judged
  against. It draws neither its desk's allowance nor the
  shared pool. The class is a worker-lifecycle form: a gpu
  pool's members are queue jobs, and read-only standing
  changes nothing in the queue's order. Fix work dispatched
  from a read-only worker's findings is a separate, counted
  dispatch — its own started event carries no such standing,
  and the exemption does not leak into it.
- **The buildable set** is read from the pool's boards in the
  boards' own staging terms: an issue that is open, carries
  none of the wait labels (``WAIT_LABELS`` — blocked,
  needs-design-decision, awaiting-verdict, waiting-external),
  and stands unclaimed. Claimed is the board's own grammar: the
  ``claimed`` label standing, or a live §3 claim in the
  comments — a comment opening ``/claim`` carrying its
  ``Agent:`` line, not ended by a later ``/release`` from the
  same agent. A head an open worker already states (its
  started event's issue ref) is staffed, not buildable-standing-
  unstaffed, and is not named.

The episode and latching terms stand in the
sustained-condition primitive (``sustained.py``, issue
#1045), which this evaluation delegates to: an episode is a
maximal run of evaluations in which the condition stands
continuously, the signal fires once per episode when the
condition has held for the pool's hold, and the episode then
latches until an evaluation finds the condition not standing.
What stands here is this signal's own stated form of them:

- The **condition** stands for a pool when its open set is
  below its order AND at least one buildable head stands
  unstaffed.
- The pool's **hold** defaults to ``DEFAULT_HOLD_SECONDS``
  — ten minutes: a finish→successor handoff completes in
  seconds to minutes, so ten minutes separates a handoff from
  a gap; the caught failure stood for hours. The latch's
  record is the state file the command persists beside the
  journal; losing it re-opens episodes, as the primitive
  states.
- A **firing** appends one journal event (type
  ``staffing.understaffed``, provenance ``derived``, ingress
  ``staffing``) carrying the evidence — the pool, the open
  count, the order, the episode's start, and the named heads —
  and emits the router's signal of the same kind to two
  receivers: the pool's owning desk and the orchestrator role.
  Both directions of the done-proof read back from the journal
  and the boards, never from this signal's own log.

The comparison is the deterministic part. **The staffing
choice stays the desk's judgment** — the signal names the gap
and the heads; it does not dispatch, claim, or staff.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .conventions import WAIT_LABELS
from .envelope import Event, make_event
from .router import ORCHESTRATOR, Signal
from .sources import IssueRecord
from .sustained import Condition, Firing, Sample, observe

#: The hold's default, in seconds (the stated form stands in
#: this module's docstring; a pool's record may override it).
DEFAULT_HOLD_SECONDS = 600.0

#: The firing's journal event type and signal kind — one name
#: for both, in the family's dotted form.
KIND = "staffing.understaffed"

_START_TYPES = {"worker": ("worker.started",), "gpu": ("gpu.job_started",)}
_END_TYPES = {
    # A worker's lifecycle ends on its finish — or on the
    # store's departure entry for it (GR #1584): a subscriber
    # that disconnected without a graceful exit stands
    # journaled as departed by the store itself, and the
    # open set reads that entry as the lifecycle's end, not
    # the absence it replaces.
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
    order: open, no wait label, unclaimed, and not stated
    by an open worker's ref. Each repo's claimed read follows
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
            if _issue_key(issue.repo, issue.number) in staffed:
                continue
            if issue_claimed(issue, forms.get(repo, "comment")):
                continue
            heads.append(issue)
    return heads


@dataclass
class PoolReading:
    pool: Pool
    open_count: int
    heads: list[IssueRecord] = field(default_factory=list)
    condition: bool = False
    since: float | None = None
    action: str = "silent"  # fired | holding | latched | silent
    #: Read-only members standing in the pool's open set
    #: (#1453): present, and named — never inside open_count.
    readonly_count: int = 0

    @property
    def head_refs(self) -> list[str]:
        return [f"{issue.repo}#{issue.number}" for issue in self.heads]


@dataclass
class StaffingReport:
    readings: list[PoolReading] = field(default_factory=list)
    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)


def _fire(pool: Pool, firing: Firing) -> tuple[Event, list[Signal]]:
    """This signal's firing form, built from the primitive's
    firing payload: the journal event and the router's signals
    carry the deciding evaluation's evidence, with the
    episode's start the primitive states."""
    heads = firing.evidence["heads"]
    named = ", ".join(heads[:3]) + (f", +{len(heads) - 3} more" if len(heads) > 3 else "")
    summary = (
        f"{pool.name}: {firing.evidence['open']} of {pool.order} standing, "
        f"{len(heads)} buildable head{'s' if len(heads) != 1 else ''} unstaffed — {named}"
    )
    readonly = int(firing.evidence.get("readonly") or 0)
    if readonly:
        summary += (f" ({readonly} read-only present, not counted)")
    evidence = {**firing.evidence, "since": firing.since}
    refs = {
        "pool": pool.name, "desk": pool.desk, "open": firing.evidence["open"],
        "order": pool.order, "heads": heads, "readonly": readonly,
    }
    event = make_event(
        KIND, occurred_at=firing.fired_at, observed_at=firing.fired_at,
        provenance="derived",
        source_key=f"staffing:{pool.name}:{firing.since:.3f}",
        source_record=evidence, ingress="staffing", sub_contact=pool.desk,
        summary=summary, refs=refs,
    )
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary, refs=dict(refs),
               event_type=KIND, occurred_at=firing.fired_at,
               signaled_at=firing.fired_at)
        for receiver in (pool.desk, ORCHESTRATOR)
    ]
    return event, signals


def evaluate(pools: list[Pool], events: list[Event], github,
             state: dict, now: float,
             claim_boards: dict | None = None) -> tuple[StaffingReport, dict]:
    """One evaluation of every pool against the journal fold and
    the boards. Pure: returns the report (with any firing's
    event and signals) and the next episode state; the caller
    appends, emits, and persists. ``state`` is the latch record
    ``{pool name: {"since": float|None, "fired": bool}}``."""
    report = StaffingReport()
    next_state: dict = {}
    for pool in pools:
        members = open_members(events, pool)
        # The counted set (#1453): read-only members stand in
        # the fold — present, and named on the reading — and
        # are excluded from the count the order judges. The
        # staffed set is the presence question, not the count:
        # a head any open member states, read-only or counted,
        # is in hand, not standing unstaffed.
        counted = {mid: m for mid, m in members.items() if not m["readonly"]}
        readonly_count = len(members) - len(counted)
        staffed = {
            key for key in (_norm_ref(m["issue_ref"]) for m in members.values())
            if key is not None
        }
        heads = buildable_heads(github, pool, staffed, claim_boards)
        reading = PoolReading(pool=pool, open_count=len(counted), heads=heads,
                              readonly_count=readonly_count)
        reading.condition = reading.open_count < pool.order and bool(heads)
        # The episode arithmetic is the sustained-condition
        # primitive's (sustained.py): this evaluation states
        # the pool's condition and hands it one sample per
        # evaluation, the sample's evidence being this reading's
        # own facts.
        evidence = {
            "pool": pool.record_dict(), "open": reading.open_count,
            "order": pool.order, "heads": reading.head_refs,
            "readonly": readonly_count,
        }
        obs = observe(
            Condition(name=pool.name, kind=KIND, hold_seconds=pool.hold_seconds),
            state.get(pool.name),
            Sample(standing=reading.condition, at=now, evidence=evidence),
        )
        reading.action = obs.action
        reading.since = obs.since
        if obs.firing is not None:
            event, signals = _fire(pool, obs.firing)
            report.events.append(event)
            report.signals.extend(signals)
        next_state[pool.name] = obs.state
        report.readings.append(reading)
    return report, next_state
