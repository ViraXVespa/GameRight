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
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

SCHEMA_VERSION = 1

PROVENANCES = ("reported", "observed", "derived")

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
    schema: int = SCHEMA_VERSION
    event_id: str = ""

    def __post_init__(self) -> None:
        if self.provenance not in PROVENANCES:
            raise ValueError(f"provenance must be one of {PROVENANCES}: {self.provenance!r}")
        if self.schema != SCHEMA_VERSION:
            raise UnknownSchema(f"event schema {self.schema}, this build reads {SCHEMA_VERSION}")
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
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))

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
