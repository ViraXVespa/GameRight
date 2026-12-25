from __future__ import annotations
from dataclasses import dataclass, field
from ..conventions import POSTURE_LABELS, WAIT_LABELS, Successor, parse_successor
from ..envelope import Event, make_event
from ..router import ORCHESTRATOR, Signal
from .readings import FORM_COMPARED, FORM_COMPUTED, INGRESS, KIND, PoolIssue, Reading, VERDICT_AGREEMENT, VERDICT_DESK_CHOSE_DIFFERENTLY, VERDICT_DESK_DISPATCHED_NOTHING, VERDICT_SHADOW_COULD_NOT_ASSIGN, _declaration_reading, _queue_reading


@dataclass
class ShadowRecord:
    """One landing's shadow computation, whole: the landing it
    answers, both readings, the headline assignment the
    declaration-first order yields, and the inputs as read —
    the record the journal event carries as its evidence."""

    repo: str
    landing_issue: int
    landing_worker: str
    landing_seq: int
    computed_at: float
    declaration: Reading
    queue: Reading
    assigned: int | None
    source: str  # the headline reading's source; "" when none
    inputs: dict = field(default_factory=dict)

    def record_dict(self) -> dict:
        return {
            "repo": self.repo,
            "landing_issue": self.landing_issue,
            "landing_worker": self.landing_worker,
            "landing_seq": self.landing_seq,
            "computed_at": self.computed_at,
            "declaration": self.declaration.record_dict(),
            "queue": self.queue.record_dict(),
            "assigned": self.assigned,
            "source": self.source,
            "inputs": dict(self.inputs),
        }


def compute_shadow(
    repo: str,
    landing_issue: int,
    landing_worker: str,
    landing_seq: int,
    issues: dict[int, PoolIssue],
    order: list[int],
    queue_record: int,
    computed_at: float,
) -> ShadowRecord:
    """The shadow assignment for one landing, from the board
    as read. ``issues`` is the pool board's open set by number;
    ``order`` the standing order's entries; ``queue_record``
    the record issue's own number, which a queue-form
    declaration names."""
    queue = _queue_reading(issues, order)
    landed = issues.get(landing_issue)
    declaration = _declaration_reading(landed, issues, queue, queue_record)
    if declaration.candidate is not None and not declaration.bar:
        assigned, source = declaration.candidate, declaration.source
    elif queue.candidate is not None and not queue.bar:
        assigned, source = queue.candidate, queue.source
    else:
        assigned, source = None, ""
    inputs = {
        "open": len(issues),
        "held": sum(1 for i in issues.values() if i.held_by),
        "staffed": sum(1 for i in issues.values() if i.staffed),
        "blocked": sum(1 for i in issues.values() if i.blockers),
        "wait_labelled": sum(
            1 for i in issues.values()
            if any(label in WAIT_LABELS for label in i.labels)),
        "declarations_standing": sum(
            1 for i in issues.values() if i.declaration is not None),
        "queue_entries": len(order),
        "queue_record": queue_record,
    }
    return ShadowRecord(
        repo=repo, landing_issue=landing_issue,
        landing_worker=landing_worker, landing_seq=landing_seq,
        computed_at=computed_at, declaration=declaration, queue=queue,
        assigned=assigned, source=source, inputs=inputs)


@dataclass
class Comparison:
    """The shadow graded against the desk's actual dispatch:
    the verdict's class and the sentence that states it."""

    verdict: str
    detail: str
    desk_issue: int | None = None

    def record_dict(self) -> dict:
        return {"verdict": self.verdict, "detail": self.detail,
                "desk_issue": self.desk_issue}


def compare_dispatch(record: ShadowRecord, desk_issue: int | None) -> Comparison:
    """Grade one shadow record against the desk's next
    dispatch for the pool (the issue its next started worker
    named), or None where the window closed with no dispatch."""
    landing = f"{record.repo}#{record.landing_issue}"
    if desk_issue is None:
        return Comparison(
            verdict=VERDICT_DESK_DISPATCHED_NOTHING,
            detail=(f"no dispatch for the pool stands in the journal "
                    f"inside the window after the landing of {landing} — "
                    f"the freed seat stood empty"))
    desk = f"{record.repo}#{desk_issue}"
    if record.assigned is None:
        bars = "; ".join(
            part for part in (
                f"declaration: {record.declaration.bar}",
                f"queue: {record.queue.bar}") if part)
        return Comparison(
            verdict=VERDICT_SHADOW_COULD_NOT_ASSIGN, desk_issue=desk_issue,
            detail=(f"the shadow could not assign after {landing} "
                    f"({bars}); the desk dispatched {desk} — the "
                    f"data's gap"))
    if record.assigned == desk_issue:
        return Comparison(
            verdict=VERDICT_AGREEMENT, desk_issue=desk_issue,
            detail=(f"shadow and desk agree on the refill after "
                    f"{landing}: {desk} (read from the "
                    f"{record.source})"))
    return Comparison(
        verdict=VERDICT_DESK_CHOSE_DIFFERENTLY, desk_issue=desk_issue,
        detail=(f"the desk dispatched {desk} after {landing}; the "
                f"shadow read {record.repo}#{record.assigned} from "
                f"the {record.source}"))


def _signals(refs: dict, summary: str, desk: str, at: float) -> list[Signal]:
    receivers = ([desk] if desk else []) + [ORCHESTRATOR]
    return [
        Signal(kind=KIND, receiver=receiver, summary=summary,
               refs=dict(refs), event_type=KIND, occurred_at=at,
               signaled_at=at)
        for receiver in receivers
    ]


def computed_event(
    record: ShadowRecord, desk: str,
) -> tuple[Event, list[Signal]]:
    """The computation's journal event, in the family's form:
    the record whole as its source record, and the evidence a
    journal reader can carry — both readings and the inputs
    as read — standing in its refs."""
    landing = f"{record.repo}#{record.landing_issue}"
    if record.assigned is not None:
        summary = (
            f"Shadow assignment for the landing of {landing}: the "
            f"freed seat would take {record.repo}#{record.assigned} "
            f"(read from the {record.source}).")
    else:
        summary = (
            f"Shadow assignment for the landing of {landing}: no "
            f"assignment stands — declaration: "
            f"{record.declaration.bar}; queue: {record.queue.bar}.")
    refs = {
        "board": record.repo, "form": FORM_COMPUTED,
        "landing_issue": record.landing_issue,
        "landing_worker": record.landing_worker,
        "landing_seq": record.landing_seq,
        "assigned": record.assigned, "source": record.source,
        "declaration": record.declaration.record_dict(),
        "queue": record.queue.record_dict(),
        "inputs": dict(record.inputs),
        "desk": desk,
    }
    event = make_event(
        KIND, occurred_at=record.computed_at,
        observed_at=record.computed_at, provenance="derived",
        source_key=(f"assignment:{record.repo}#{record.landing_issue}"
                    f":{record.landing_seq}"),
        source_record=record.record_dict(), ingress=INGRESS,
        sub_contact=desk, repo=record.repo, refs=refs, summary=summary)
    return event, _signals(refs, summary, desk, record.computed_at)


def compared_event(
    record: ShadowRecord, comparison: Comparison, desk: str,
    compared_at: float,
) -> tuple[Event, list[Signal]]:
    """The comparison's journal event: the shadow record and
    its grade, carried whole."""
    summary = f"Shadow comparison — {comparison.detail}."
    refs = {
        "board": record.repo, "form": FORM_COMPARED,
        "landing_issue": record.landing_issue,
        "landing_worker": record.landing_worker,
        "landing_seq": record.landing_seq,
        "assigned": record.assigned, "source": record.source,
        "declaration": record.declaration.record_dict(),
        "queue": record.queue.record_dict(),
        "inputs": dict(record.inputs),
        "desk_issue": comparison.desk_issue,
        "verdict": comparison.verdict, "desk": desk,
    }
    evidence = record.record_dict()
    evidence["comparison"] = comparison.record_dict()
    event = make_event(
        KIND, occurred_at=compared_at, observed_at=compared_at,
        provenance="derived",
        source_key=(f"assignment:{record.repo}#{record.landing_issue}"
                    f":{record.landing_seq}:compared"),
        source_record=evidence, ingress=INGRESS, sub_contact=desk,
        repo=record.repo, refs=refs, summary=summary)
    return event, _signals(refs, summary, desk, compared_at)
