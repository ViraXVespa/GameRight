from __future__ import annotations
import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo
from .refusals import DIRECTED_TYPE, FLAG_CLEARED_TYPE, FLAG_STOPPED_TYPE, LINE_WORD_LIMIT, PHASES, PROVENANCES, SCHEMA_VERSION, assignment_refusal, direction_refusal, door_refusal, flag_refusal, line_word_count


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
    #: The worker's declared assignment (GR #3026): the
    #: steps the worker is supposed to be doing, stated
    #: by the assigning side on its seating movement —
    #: each letter of ASSIGNMENT_STEPS at most once, in
    #: the canonical order. The assignment is the
    #: seating's statement, never the worker's own, and
    #: never a derivation from the phase above: the
    #: phase is the step the worker states it stands
    #: in, inside this assignment. An event that
    #: carries none states nothing.
    assignment_steps: str = ""
    #: The routing the assignment was made by naming
    #: one (GR #3026), stated beside the step-set where
    #: the assigner assigned that way; absent where
    #: the assignment was an explicit set. Carried as
    #: stated — no reader expands the name into the
    #: set, and no reader repairs a disagreement
    #: between the two: the record carries the
    #: assignment as stated, and a disagreement is a
    #: defect visible on its face.
    assignment_routing: str = ""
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
        if self.assignment_steps:
            refusal = assignment_refusal(self.assignment_steps)
            if refusal:
                raise ValueError(refusal)
        if self.type == DIRECTED_TYPE:
            refusal = direction_refusal(
                sub_contact=self.sub_contact, worker=self.worker,
                refs=self.refs, line=self.line)
            if refusal:
                raise ValueError(refusal)
        if self.type in (FLAG_STOPPED_TYPE, FLAG_CLEARED_TYPE):
            refusal = flag_refusal(
                event_type=self.type, worker=self.worker,
                refs=self.refs)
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
        if not self.assignment_steps:
            data.pop("assignment_steps", None)
        if not self.assignment_routing:
            data.pop("assignment_routing", None)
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
