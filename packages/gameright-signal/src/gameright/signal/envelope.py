"""The event envelope (plan §3.6).

Every movement the signaling layer carries is one immutable event in
this envelope. The journal stores events and nothing else: facts that
something happened, with source links and timestamps — never what is
true now. An event carries no issue bodies, no diffs, no tokens, and
no personal data beyond names already on the public records.

Two identities ride on every event, and the distinction is the
dedupe mechanism:

- ``source_key`` names the source record or transition the event was
  derived from (a comment's id, an issue's close at a stated
  ``updated_at``, a queue job's finish). The same source movement
  seen by both intake paths — reported and observed — derives the
  same ``source_key``, so the router fires it once.
- ``source_hash`` is the SHA-256 of the canonical source record the
  adapter read, so a later read can prove the event was derived from
  the record it claims.

``occurred_at`` is the source's clock; ``observed_at`` is ours. Both
ride along so clock skew is visible, never silent (§4.5: elapsed
times are computed from timestamps, never narrated).

An event may also carry a **viewer line** (``line``, the Author's
stated form on #951, 2026-12-17): at most 15 words of plain
language for an outside viewer, written by the worker doing the
work at the moment of movement, as a field on the emission it
already sends. The envelope holds the authored words verbatim and
refuses a line over the limit — the store never trims an author's
words into the limit, because a machine cut wearing the author's
name would falsify the line's provenance. Where no line was
authored, derivation at serve time may extract one from the text
the event itself carries (see ``lines.py``); the authored field
here is the only line the journal ever stores.

An event may likewise carry a worker's **work label**
(``label``): the worker's own words for the work in its hands,
riding its started movement. The board states a worker's
name from the label where one stands — the raw session
identifier an event's ``worker`` field carries is for joins in
the feed, never for a viewer's eye.

An event may likewise carry a worker's **GUIP phase**
(``phase``, issue #1079, the Author's direction of 2026-12-17:
"we should have them signal their GUIP state"): the step of
the house's work loop — Gather, Understand, Implement, Prove —
the worker stands in, stated by the worker itself on its
lifecycle movements (its started states the step it takes the
work up in; its finished, the step the work ended in). The
field is optional and additive: an emission that carries none
is complete as it stands, and nothing anywhere infers a phase
from silence — the board's coarse read of a standing worker
that stated none is a derivation the board states as its
own (docs/signal.md), never a value written back into the
journal under the worker's name. A phase outside the four
steps is refused here, in plain words, rather than carried
into the record under a name the loop does not state.

An event may likewise carry a worker's **door** (``door``,
issues #1157, #1229): a door of the carried map
(``design/routes.yaml``) — the door the work's address
resolves to, the deconfliction line it was dispatched along
(the Author's direction on #951, 2026-12-17: the work is
dispatched by door/job so it doesn't collide). A door name
is that door's name as the map declares it, in plain words:
at most ``DOOR_CHAR_LIMIT`` characters, a single line — no
control or format characters — and nothing else is a door.
The field is optional and additive, in the phase field's
form: stated by the dispatcher on the worker's lifecycle
emissions (the dispatch/finish wrapper's ``--door``, on both
acts — the door's name, or the ``door.job`` address the work
was dispatched under), resolved by the wrapper against the
standing tree's map before it rides the record
(``doorresolve``), derived by the script reader at the spawn
join where the worker's brief states one in the same form,
and never inferred — a worker dispatched before the supply
stood, or whose desk named no door, carries none, and the
absence is the record's, stated, not papered over. This
envelope guards the name's form only: it holds no map and
resolves nothing, and carries the resolved door verbatim.
A name outside the grammar is refused here, in plain words,
rather than carried into the record under a name the map
does not hold.

One event type is denominated whole here, because its form
is the contract several doors share: the **direction event**
(``principal.directed``, issue #1082, the Author's ask of
2026-12-17: livestream mode — "off by default, her switch
alone; while on, the page carries her direction as events,
never raw chat text"). The deployment's declared principal
— the Author — directs a desk or a worker at a piece of
work, and the desk that received the direction records it
at the act of receiving. The event states who she directed
(a desk, in ``sub_contact``; a worker, in ``worker``, where
the direction was aimed at one), at what (the work's
reference, in ``refs``), and a summary of the direction in
the ``line`` field — under the viewer line's own discipline:
at most ``LINE_WORD_LIMIT`` words of plain language,
**authored by the receiving desk at the act of receiving**,
the way a worker authors its line. The summary is never
raw chat text and never extracted from chat text by a
model: a direction no desk has stated in summary form is
not in the journal at all. The form is enforced here, in
plain words, at every door the envelope guards: a direction
event naming no directed party, carrying no work
reference, or carrying no authored summary is refused
rather than recorded half-stated. Recording is not gated
by the board's livestream switch — the journal is the
house's record, and a direction is recorded when it is
received whether or not any page is watching; the switch
gates only the page's carrying (docs/signal.md states the
mode's whole denomination).

A second principal type stands beside it: the **facepalm
event** (``principal.facepalm``, issue #1377, the Author's
commission of 2026-12-19: her 🤦 incorporated into the live
signal chain so her disappointment in the clankers can be
watched as it happens). The Author lands a 🤦 in a work
chat — as a reaction on a message, or in her own message's
text — and a deterministic reader derives one event per
source record: the desk the chat belongs to in
``sub_contact``, and in ``refs`` the chat, the message the
marker stands on (for a reaction, the message reacted to;
for text, her message itself), and the form
(``reaction`` or ``message``). Its provenance is
``observed`` — derived from the runtime's own record by a
reader, never reported by a desk — and its summary is the
deriver's mechanical statement ("The Author 🤦 in
{desk}"), built from the event's own fields: it carries
no chat text, no authored line, and no model's reading.
The form is enforced here, in plain words, at every door:
a facepalm naming no desk, carrying no chat or no
message, or naming a form outside the two the source
stands in is refused rather than recorded half-stated.
Like a direction, a facepalm is the principal's act, not
movement of any item: it folds into no item's state, no
desk, and no worker, and the page carries it only under
livestream mode, live, under the direction gate's own
terms (docs/signal.md states the mode's whole
denomination).
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

SCHEMA_VERSION = 1

PROVENANCES = ("reported", "observed", "derived")

#: The GUIP steps a worker's phase may name (issue #1079), in
#: the loop's own order: the order the board's distance bands
#: read (Gather nearest its desk, Prove farthest).
PHASES = ("gather", "understand", "implement", "prove")

#: The viewer line's limit, in words (the Author's stated form
#: on #951): a line is narration for an audience, short enough to
#: read at a glance on the board's face.
LINE_WORD_LIMIT = 15


def line_word_count(text: str) -> int:
    """A line's length in words: whitespace-separated tokens."""
    return len(text.split())


#: A door name's limit, in characters (issue #1157): the cap
#: the label derivation's screen family carries — a door's
#: name is a name, short enough to stand on the board's face.
DOOR_CHAR_LIMIT = 120


def door_refusal(door: str) -> str:
    """Why this door stands outside the grammar, in plain
    words, or "" where it stands inside it (issues #1157,
    #1229): a door name is a door of the carried map, stated
    in plain words — at most DOOR_CHAR_LIMIT characters, a
    single line, no control or format characters. This
    grammar guards the name's form only; whether the name
    resolves is the map's question, answered at the wrapper
    (``doorresolve``). The envelope raises this refusal and
    the wrappers name it, so the grammar stands in one place."""
    if len(door) > DOOR_CHAR_LIMIT:
        return (
            f"a worker's door is at most {DOOR_CHAR_LIMIT} characters: "
            f"this one carries {len(door)} — the door is a door of the "
            "carried map, stated in plain words, and a name over "
            "the cap is refused, never trimmed"
        )
    if any(unicodedata.category(ch) in ("Cf", "Cc") for ch in door):
        return (
            "a worker's door is a single line of plain words: this one "
            "carries characters that are not — state the door's name "
            "in plain words, or state none"
        )
    return ""

#: The direction event's type (issue #1082): the deployment's
#: declared principal directing a desk or a worker at a piece
#: of work, recorded by the desk that received the direction.
#: The principal's other first-class type is the GitHub
#: adapter's ``principal.commented``; this one is the desks'
#: own record, and no adapter derives it.
DIRECTED_TYPE = "principal.directed"

#: The facepalm event's type (issue #1377): the Author's
#: 🤦 landed in a work chat, derived by a reader from the
#: runtime's own record of her reaction or her message.
FACEPALM_TYPE = "principal.facepalm"

#: The two source forms a facepalm stands in: the marker
#: as a reaction on a message, or in her message's text.
FACEPALM_FORMS = ("reaction", "message")


def facepalm_refusal(*, sub_contact: str, refs: dict) -> str:
    """Why this facepalm event stands outside the form, in
    plain words, or "" where it stands inside it (issue
    #1377): a facepalm event states the desk it landed on
    (``sub_contact``) and, in ``refs``, the chat it landed
    in, the message it stands on, and its form — a reaction
    on a message, or the marker in her message's own text.
    The envelope raises this refusal and the publish doors
    name it, so the form stands in one place."""
    if not sub_contact:
        return (
            "a facepalm event names the desk it landed on — the "
            "desk its chat belongs to (--desk); this one names "
            "none, and a marker that landed nowhere is not a "
            "facepalm in the chain"
        )
    if not refs.get("chat"):
        return (
            "a facepalm event names the chat it landed in "
            "(refs' chat, carried by --chat); this one names "
            "none, and a marker with no chat stands nowhere"
        )
    if not refs.get("message"):
        return (
            "a facepalm event names the message it stands on "
            "(refs' message, carried by --message — for a "
            "reaction, the message reacted to; for text, her "
            "message itself); this one names none"
        )
    if refs.get("form") not in FACEPALM_FORMS:
        return (
            "a facepalm event names its form — \"reaction\" or "
            "\"message\" (--form), the two forms the marker "
            "stands in; this one names neither"
        )
    return ""


def direction_refusal(*, sub_contact: str, worker: str, refs: dict,
                      line: str) -> str:
    """Why this direction event stands outside the form, in
    plain words, or "" where it stands inside it (issue
    #1082): a direction event states who the Author directed
    (a desk in ``sub_contact``, or a worker in ``worker``),
    at what (the work's reference in ``refs`` — an
    ``issue_ref``, or an issue or PR number), and its
    summary in the ``line`` field, authored by the receiving
    desk in the viewer line's discipline. The envelope
    raises this refusal and the publish doors name it, so
    the form stands in one place. (The line's word limit is
    the standing check every event passes, not this one's.)"""
    if not sub_contact and not worker:
        return (
            "a direction event names who the Author directed — a desk "
            "(--desk) or a worker (--worker); this one names neither, "
            "and a direction at no one is not a direction"
        )
    if not (refs.get("issue_ref") or refs.get("issue") or refs.get("pr")):
        return (
            "a direction event names the work it was aimed at — an "
            "issue reference (--issue-ref GameRight#1082, or --issue / "
            "--pr with --repo); this one carries no reference, and a "
            "direction at nothing is not a direction"
        )
    if not line.strip():
        return (
            "a direction event carries its summary in the receiving "
            "desk's own words (--line, at most 15 words of plain "
            "language) — never raw chat text; this one carries none, "
            "and an unsummarised direction is not recorded"
        )
    return ""


#: The deployment's display timezone: signals render their times
#: in it, always with the zone named (§4.5 provenance). A
#: deployment declares its zone in its configuration
#: (deployment.json's `display_tz`, applied by
#: configure_display_tz when a deployment is loaded); a deployment
#: that declares none renders in UTC.
_display_tz = ZoneInfo("UTC")


def configure_display_tz(name: str) -> None:
    """Apply the deployment's declared display timezone."""
    global _display_tz
    _display_tz = ZoneInfo(name)


def display_tz() -> ZoneInfo:
    return _display_tz


class UnknownSchema(Exception):
    """An envelope whose schema this build cannot read. The router
    dead-letters these loudly instead of half-parsing them (§12)."""


def hash_record(record: dict) -> str:
    """SHA-256 of a source record's canonical JSON."""
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def format_ts(ts: float) -> str:
    """An epoch timestamp rendered for a signal line, zone named."""
    return datetime.fromtimestamp(ts, _display_tz).strftime("%Y-%m-%d %H:%M:%S %Z")


@dataclass(frozen=True)
class Event:
    type: str
    occurred_at: float
    observed_at: float
    provenance: str
    source_key: str
    source_hash: str
    ingress: str = ""
    sub_contact: str = ""
    worker: str = ""
    repo: str = ""
    refs: dict = field(default_factory=dict)
    summary: str = ""
    line: str = ""
    #: The worker's work label (#951): the worker's own words
    #: for the work in its hands, carried on its started
    #: movement (the script reader derives it from the worker's
    #: own task brief). The board states a worker's name
    #: from it where it stands; the raw session identifier is
    #: for joins in the feed, never for a viewer's eye.
    label: str = ""
    #: The worker's GUIP phase (#1079): the step of the work
    #: loop the worker states it stands in, one of PHASES,
    #: carried on its lifecycle movements. Stated by the worker
    #: alone; an event that carries none states nothing, and
    #: no reader upgrades a silence into a claim.
    phase: str = ""
    #: The worker's door (#1157, re-derived by #1229): a
    #: door of the carried map — the door the work's address
    #: resolves to — carried on its lifecycle movements.
    #: Stated by the dispatcher and resolved against the
    #: standing tree's map at the wrapper, or derived by
    #: the script reader where the worker's brief states
    #: one in the same form; an event that carries none
    #: states nothing, and no reader infers a door the
    #: supply did not resolve.
    door: str = ""
    schema: int = SCHEMA_VERSION
    event_id: str = ""

    def __post_init__(self) -> None:
        if self.provenance not in PROVENANCES:
            raise ValueError(f"provenance must be one of {PROVENANCES}: {self.provenance!r}")
        if self.schema != SCHEMA_VERSION:
            raise UnknownSchema(f"event schema {self.schema}, this build reads {SCHEMA_VERSION}")
        if self.phase and self.phase not in PHASES:
            raise ValueError(
                f"a worker's phase is one of {PHASES}: {self.phase!r} — "
                "the loop states four steps, and a phase outside "
                "them is refused rather than carried under a name the "
                "record does not hold"
            )
        if self.door:
            refusal = door_refusal(self.door)
            if refusal:
                raise ValueError(refusal)
        if self.type == DIRECTED_TYPE:
            refusal = direction_refusal(
                sub_contact=self.sub_contact, worker=self.worker,
                refs=self.refs, line=self.line)
            if refusal:
                raise ValueError(refusal)
        if self.type == FACEPALM_TYPE:
            refusal = facepalm_refusal(
                sub_contact=self.sub_contact, refs=self.refs)
            if refusal:
                raise ValueError(refusal)
        if self.line.strip() and line_word_count(self.line) > LINE_WORD_LIMIT:
            raise ValueError(
                f"a viewer line is at most {LINE_WORD_LIMIT} words: "
                f"this one carries {line_word_count(self.line)} — the line is "
                "refused, never trimmed, so the words on the board stay the author's"
            )
        if not self.event_id:
            object.__setattr__(self, "event_id", self._derive_id())

    def _derive_id(self) -> str:
        material = {
            "type": self.type,
            "source_key": self.source_key,
            "source_hash": self.source_hash,
            "occurred_at": self.occurred_at,
        }
        return hash_record(material)

    @property
    def dedupe_key(self) -> str:
        """The identity the router dedupes on: the same source
        movement, seen by any intake path, keys identically."""
        return f"{self.type}|{self.source_key}"

    def canonical(self) -> str:
        data = asdict(self)
        # An event that carries no authored line canonicalizes
        # exactly as it did before the field existed, so every
        # event already chained in a standing journal verifies
        # byte-identically; an authored line is part of its own
        # event's chained record.
        if not self.line:
            data.pop("line", None)
        if not self.label:
            data.pop("label", None)
        if not self.phase:
            data.pop("phase", None)
        if not self.door:
            data.pop("door", None)
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        schema = data.get("schema", SCHEMA_VERSION)
        if schema != SCHEMA_VERSION:
            raise UnknownSchema(f"event schema {schema}, this build reads {SCHEMA_VERSION}")
        known = {name for name in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in known})


def make_event(
    type: str,
    *,
    occurred_at: float,
    observed_at: float,
    provenance: str,
    source_key: str,
    source_record: dict | None = None,
    source_hash: str = "",
    **fields,
) -> Event:
    """Build an event, hashing the source record when one is given."""
    if source_record is not None:
        source_hash = hash_record(source_record)
    return Event(
        type=type,
        occurred_at=occurred_at,
        observed_at=observed_at,
        provenance=provenance,
        source_key=source_key,
        source_hash=source_hash,
        **fields,
    )
