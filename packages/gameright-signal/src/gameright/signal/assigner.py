"""The shadow assigner (issue #1187): on a landing in a pool,
the assignment the freed seat would take — computed from board
data, recorded in the journal, dispatching nothing.

The commission is the Author's (2026-12-18): "worker finishes,
PR merges, other workers are polled, first open issue in the
chain that isn't currently being touched by an active worker is
handed to a new worker" — GameRight pool first, shadow
assignments first, then live on the evidence. This module is
the shadow: the computation and its record. The live flip is a
second, named act, gated on this record under the terms on
#1187's face, and is the Author's to call.

The stated form — every input is a board read; the module
states no pool, order, or issue of its own:

- **The declaration reading.** The landed issue's §4.2
  successor declaration (``conventions.parse_successor``, read
  per face text — body, then each comment — so a prose mention
  never manufactures a record, the #971 discipline). A
  declaration naming an issue is the chain's next link; a
  declaration naming the pool's standing-order record reads
  the queue's head instead; a declaration naming an action is
  recorded as an action, never guessed into an assignment; an
  explicit ``successor: none`` is a terminal reading; no
  declaration is itself a named reading.
- **The queue reading.** The pool's standing order standing as
  board data: one designated issue on the board whose body
  carries the ordered queue (``parse_standing_order``). The
  reading is the first entry that stands assignable. GR #1325
  extends this record's form desk-wide; GR #1309's successor
  wake reads its head — one form, three readers.
- **Assignability** is the board's own staging judgement, in
  the staffing evaluation's terms: open, unheld (the board's
  claim grammar — the ``claimed`` label or a live §3 claim),
  not stated by an open worker, carrying no wait label
  (``WAIT_LABELS``) and no posture label (``POSTURE_LABELS``
  — audit, blind: commissioned-form work the pool never
  draws), and standing under no open native
  blocker. An issue whose native links could not be read is
  never judged assignable — an unread reading is a bar named
  as unread, never a guessed pass (the board-state
  reconciler's discipline).

Every shadow record carries BOTH readings — the declaration's
candidate and the queue's, each with its bar where one stands —
so the record itself shows which reading carries the pool's
order. That is the evidence the plan leaves the chain question
to (course-correction steps 19–20): the native/declaration
reading and the recorded-order reading, graded against the
desk's actual fills, landing by landing. The headline
assignment is the declaration's where it stands, else the
queue's, else none — with the reason named, never a guess:
what the assigner cannot assign it names, as a signal with
the reason (the issue's own bound).

The comparison is the record's second half. When the desk's
next dispatch for the pool stands in the journal (the next
``worker.started`` naming an issue), the shadow's reading is
graded against it: agreement, or a divergence named by class
— the desk chose differently (both issues named), the desk
dispatched nothing inside the window (the refill failure's
own class), or the shadow could not assign where the desk
could (the data's gap, subclassed by the shadow's stated
bar). The window is the caller's stated constant; the first
resolution stands.

Emission is the family's form: one journal event per
computation and per comparison under the kind
``assignment.shadow``, the form carried in refs (``computed``
| ``compared``), provenance ``derived``, ingress ``assigner``,
routed to the owning desk and the orchestrator. An assignment
is a fact about a moment, not a standing condition, so no
episode latch stands here: the episode's identity is the
landing itself, carried in the source key, and the journal's
dedupe makes a re-delivery harmless. The caller's cursor over
the journal is the discipline that answers each landing once
(the staffing runner's mirror cursor, in its standing form).

The weighing this build decided, stated once here as on the
landing record: declarations alone scatter the pool's order
across faces and leave most landings unread (the actuator
case of 2026-12-18 measured zero declarations on ten sampled
faces); a queue record alone severs the chain link from the
faces that carry it, and the §4.2 declaration — the finish
gate's own input — would stand unused. The composed form
costs two reads and a record to keep current; what would
change the choice is the shadow's own evidence — a run where
one reading agrees with the desk and the other diverges
systematically retires the diverging half.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .conventions import POSTURE_LABELS, WAIT_LABELS, Successor, parse_successor
from .envelope import Event, make_event
from .router import ORCHESTRATOR, Signal

#: The shadow record's journal event type and signal kind —
#: one name for the family's firings, the form in refs.
KIND = "assignment.shadow"

#: The emission's ingress on the envelope: the assigner is
#: the act that computes the record.
INGRESS = "assigner"

FORM_COMPUTED = "computed"
FORM_COMPARED = "compared"

#: The comparison verdicts — the divergence classes the gate
#: terms on #1187's face count.
VERDICT_AGREEMENT = "agreement"
VERDICT_DESK_CHOSE_DIFFERENTLY = "desk-chose-differently"
VERDICT_DESK_DISPATCHED_NOTHING = "desk-dispatched-nothing"
VERDICT_SHADOW_COULD_NOT_ASSIGN = "shadow-could-not-assign"

_REF_RE = re.compile(r"(?:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)?#(\d+)")


@dataclass
class PoolIssue:
    """One open issue of the pool's board, as read: the facts
    the assignability judgement and the declaration reading
    consume, and nothing else."""

    number: int
    title: str = ""
    labels: tuple[str, ...] = ()
    held_by: str = ""  # the live claim's agent; "" when unheld
    staffed: bool = False  # an open worker states this issue
    blockers: tuple[int, ...] = ()  # native blockers standing open
    blockers_read: bool = True  # False: the links could not be read
    declaration: Successor | None = None


@dataclass
class Reading:
    """One reading's outcome: the candidate it names (or
    None), the bar that stopped it (or ""), and its source."""

    candidate: int | None = None
    bar: str = ""
    source: str = ""  # declaration | declaration-queue | standing-order

    def record_dict(self) -> dict:
        return {"candidate": self.candidate, "bar": self.bar,
                "source": self.source}


def bar_for(issue: PoolIssue) -> str:
    """Why an issue does not stand assignable, in plain words;
    "" when it stands assignable. The board's staging terms,
    judged in the order a desk would state them."""
    if issue.held_by:
        return f"held by {issue.held_by}"
    if issue.staffed:
        return "an open worker already states it"
    postures = [label for label in issue.labels if label in POSTURE_LABELS]
    if postures:
        return (f"carries the posture label '{postures[0]}' — "
                "commissioned-form work, not pool-drawn")
    waits = [label for label in issue.labels if label in WAIT_LABELS]
    if waits:
        return f"carries the wait label '{waits[0]}'"
    if not issue.blockers_read:
        return "its native links could not be read — not judged"
    if issue.blockers:
        named = ", ".join(f"#{n}" for n in issue.blockers)
        return f"stands blocked by {named}, still open"
    return ""


def read_declaration(texts: list[str]) -> Successor | None:
    """The §4.2 declaration standing on a face, read per text
    (body, then comments): the first text carrying a record
    with a target or an explicit terminal stands; a text whose
    only record is an incomplete phantom (a prose mention the
    reader shaped into empty fields, the #971 find) never
    shadows a real declaration standing in a later text."""
    fallback: Successor | None = None
    for text in texts:
        record = parse_successor(text or "")
        if record is None:
            continue
        if record.terminal or record.target:
            return record
        if fallback is None:
            fallback = record
    return fallback


# An entry of the queue: a list line whose content LEADS with its
# issue reference (a marker, then the reference, then any note). The
# lead requirement is the grammar's teeth, and the block is anchored
# on the record's Standing order HEADING, never on a prose mention of
# the words: the record's own introduction names the standing order in
# prose before the heading stands, and its bold-led paragraphs name
# other issues in passing. A first driven specimen (2026-12-19) read
# the block from the prose mention and took a maintenance paragraph
# for an entry, reading the queue as the one issue that paragraph
# named; the cure below is that specimen's.
_ENTRY_RE = re.compile(
    r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?\s*\**\s*"
    r"(?:[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+|[A-Za-z][A-Za-z0-9_\-]*)?#(\d+)"
    r"|^\s*(?:[-*+]\s+|\d+[.)]\s+)?\s*\**\s*#(\d+)")


def parse_standing_order(body: str) -> list[int]:
    """The queue standing in the record issue's body: the issue
    reference leading each list line under the record's Standing
    order heading, in the heading block's order. A line's later
    references are its note's, for readers; sections outside the
    heading's block — the seed's appended list among them — are
    not the queue."""
    lines = (body or "").splitlines()
    start = None
    for index, line in enumerate(lines):
        if line.lstrip().startswith("#") \
                and "standing order" in line.lower():
            start = index + 1
            break
    if start is None:
        return []
    order: list[int] = []
    for line in lines[start:]:
        if line.lstrip().startswith("#"):
            break
        match = _ENTRY_RE.match(line)
        if match:
            order.append(int(match.group(1) or match.group(2)))
    return order


def _declaration_reading(
    landed: PoolIssue | None,
    issues: dict[int, PoolIssue],
    queue: Reading,
    queue_record: int,
) -> Reading:
    if landed is None or landed.declaration is None:
        return Reading(bar="no successor declaration stands on the "
                           "landed issue's face", source="declaration")
    declaration = landed.declaration
    if declaration.terminal:
        return Reading(bar="the landed issue declares itself terminal "
                           "(successor: none)", source="declaration")
    target = declaration.target or ""
    match = _REF_RE.search(target)
    if match and int(match.group(1)) == queue_record:
        return Reading(candidate=queue.candidate, bar=queue.bar,
                       source="declaration-queue")
    if match:
        number = int(match.group(1))
        candidate = issues.get(number)
        if candidate is None:
            return Reading(bar=f"the declared successor #{number} does "
                               "not stand open on the board",
                           source="declaration")
        return Reading(candidate=number, bar=bar_for(candidate),
                       source="declaration")
    if "standing order" in target.lower():
        return Reading(candidate=queue.candidate, bar=queue.bar,
                       source="declaration-queue")
    return Reading(bar=f"the declaration names an action, not an "
                       f"issue: {target}", source="declaration")


def _queue_reading(
    issues: dict[int, PoolIssue],
    order: list[int],
) -> Reading:
    barred: list[str] = []
    for number in order:
        issue = issues.get(number)
        if issue is None:
            barred.append(f"#{number}: does not stand open on the board")
            continue
        bar = bar_for(issue)
        if not bar:
            return Reading(candidate=number, source="standing-order")
        barred.append(f"#{number}: {bar}")
    if not order:
        return Reading(bar="the standing order carries no entries",
                       source="standing-order")
    return Reading(
        bar=(f"every queue entry stands barred ({len(barred)} of "
             f"{len(order)}); the head: {barred[0]}"),
        source="standing-order")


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
