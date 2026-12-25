from __future__ import annotations
import re
from dataclasses import dataclass, field
from ..conventions import POSTURE_LABELS, WAIT_LABELS, Successor, parse_successor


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
