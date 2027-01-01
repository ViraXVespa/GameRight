from __future__ import annotations
from dataclasses import asdict, dataclass, field


@dataclass
class CommentRecord:
    id: str
    author: str
    body: str
    created_at: float
    updated_at: float

    def record_dict(self) -> dict:
        return asdict(self)


@dataclass
class IssueRecord:
    repo: str
    number: int
    title: str
    state: str  # open | closed
    author: str = ""
    labels: tuple[str, ...] = ()
    body: str = ""
    comments: tuple[CommentRecord, ...] = ()
    created_at: float = 0.0
    updated_at: float = 0.0
    closed_at: float | None = None
    # The milestone's title, or "" when none stands — the
    # board-state reconciler's grouping axis reads it (#1181).
    milestone: str = ""
    # The assignment field's logins (issue #1460): on an
    # assignment-form board the field carries THAT the issue
    # is held — the holder's identity stands in the journal's
    # claim events, never here.
    assignees: tuple[str, ...] = ()

    def record_dict(self) -> dict:
        data = asdict(self)
        data["labels"] = list(self.labels)
        data["assignees"] = list(self.assignees)
        return data


@dataclass
class PRRecord:
    repo: str
    number: int
    title: str
    state: str  # open | closed
    merged: bool = False
    merged_at: float | None = None
    author: str = ""
    labels: tuple[str, ...] = ()
    body: str = ""
    comments: tuple[CommentRecord, ...] = ()
    created_at: float = 0.0
    updated_at: float = 0.0
    head_sha: str = ""
    mergeable: bool | None = None
    checks: str = "none"  # success | failure | pending | none — the rollup
    closing_refs: tuple[int, ...] = ()  # issue numbers this PR closes on merge

    def record_dict(self) -> dict:
        data = asdict(self)
        data["labels"] = list(self.labels)
        data["closing_refs"] = list(self.closing_refs)
        return data


@dataclass
class JobRecord:
    id: str
    state: str  # queued | running | finished | failed
    kind: str = ""  # productive | verification | "" (unclassified)
    issue_ref: str = ""  # e.g. "DepthDriver#2340"
    submitted_at: float = 0.0
    started_at: float | None = None
    finished_at: float | None = None
    restarts: int = 0

    def record_dict(self) -> dict:
        return asdict(self)


@dataclass
class WorkerRecord:
    worker_id: str
    sub_contact: str = ""
    issue_ref: str = ""
    state: str = "running"  # running | finished
    started_at: float = 0.0
    last_heartbeat: float = 0.0
    finished_at: float | None = None
    heartbeat_interval: float = 900.0  # the declared interval (§5 #4)
    # The worker's own viewer line (#951): plain language for an
    # outside viewer, at most 15 words, authored by the worker
    # doing the work at the moment of movement and carried on
    # the emission it already sends — never written by anyone
    # else on the worker's behalf.
    line: str = ""
    # The worker's work label (#951): its own words for the work
    # in its hands, carried on its started emission.
    label: str = ""
    # The worker's GUIP phase (#1079): the step of the work
    # loop the worker states it stands in (one of the
    # envelope's PHASES), carried on its lifecycle emissions —
    # the started states the step it takes the work up in, a
    # finished the step the work ended in. Stated by the
    # worker alone; an empty phase states nothing.
    phase: str = ""
    # The worker's door (#1157, re-derived by #1229): a door
    # of the carried map — the door the work's address
    # resolves to — carried on its lifecycle emissions. The
    # wrapper resolves the dispatcher's statement against
    # the standing tree's map before the record is written;
    # an empty door states nothing.
    door: str = ""
    # The worker's declared assignment (GR #3026): the
    # step-set the assigning side stated at seating
    # (the envelope's ASSIGNMENT_STEPS grammar), and
    # the routing's name beside it where the
    # assignment was made by naming one — carried on
    # the started emission, by the assigner, never by
    # the worker itself. An empty step-set states no
    # assignment.
    assignment_steps: str = ""
    assignment_routing: str = ""
    # The worker that spawned this one, where the record knows
    # it (#1018): the emission form's parent field, and the
    # session-file source's spawn join. The runtime adapter's
    # derivers carry it into the events' refs.
    parent: str = ""
    # The worker's read-only standing (#1453): a read/measure/
    # report-only worker, stated by the dispatching desk on
    # the started emission. The Author's policy (2026-12-10:
    # readonly workers don't count against the limits) in the
    # record's own form: the runtime adapter carries the
    # standing into the started event's refs, and the pool-
    # staffing comparison reads it there — present in the
    # fold, excluded from the counted set. Fix work from a
    # read-only worker's findings is a separate dispatch and
    # carries no such standing.
    readonly: bool = False
    # The worker's agent id (#2793): the runtime's own id
    # for the seat, where the dispatch states it — the id
    # the Surface Monitor's legs key on, stated on the
    # started record so the layer's records can join the
    # two names the paths key differently. An empty id
    # states nothing.
    agent_id: str = ""
    # The worker's private standing (#2793): the dispatch's
    # own mark, stated by the dispatching desk on the
    # started emission — the session does not stand in the
    # layer at all: no row, no movement, no count in any
    # figure or extent. The runtime adapter carries the
    # standing into the started event's refs, and the write
    # side records the mark in the layer (private_marks)
    # under every name the record states, landing nothing
    # else for it; every ingestion path honors the mark
    # from the moment it stands. Never inferred from
    # content, never retroactive: the mark governs what
    # enters from the marked dispatch forward.
    private: bool = False

    def record_dict(self) -> dict:
        return asdict(self)


@dataclass
class GateRecord:
    gate_id: str
    title: str
    state: str  # held | released | parked | closed
    held_work: str = ""

    def record_dict(self) -> dict:
        return asdict(self)


@dataclass
class FlagRecord:
    """One flag on the studio surface: who raised it, at what, when."""

    flag_id: str
    person: str
    subject: str = ""
    raised_at: float = 0.0
    resolved: bool = False

    def record_dict(self) -> dict:
        return asdict(self)
