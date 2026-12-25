from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo


PRODUCTIVE = "productive"


VERIFICATION = "verification"


UNCLASSIFIED = "unclassified"


HOST_TZ = ZoneInfo("America/Chicago")


class QueueReadError(Exception):
    """A snapshot read failed; the queue's state is UNKNOWN."""


def epoch_of(value, fallback: float) -> float:
    """Epoch seconds for a queue record's timestamp.

    Accepts an epoch number, a datetime, or an ISO string; a naive
    ISO string is read on the GPU host's clock (America/Chicago).
    None — a stamp the record does not carry — falls back."""
    if value is None:
        return fallback
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, datetime):
        return value.timestamp()
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return fallback
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=HOST_TZ)
    return parsed.timestamp()


@dataclass(frozen=True)
class JobRecord:
    """One queue job, from its job file (pending/running/done)."""

    id: str
    title: str
    submitted_by: str | None
    kind: str | None
    created_at: str | None
    priority: int | None = None
    issue: str | None = None        # e.g. "DepthDriver#2340"
    feeder_entry: str | None = None
    args: tuple = ()
    started_at: str | None = None   # start evidence, when a source has it
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict, started_at: str | None = None):
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            submitted_by=data.get("submitted_by"),
            kind=data.get("kind"),
            created_at=data.get("created_at"),
            priority=data.get("priority"),
            issue=data.get("issue"),
            feeder_entry=data.get("feeder_entry"),
            args=tuple(data.get("args") or ()),
            started_at=started_at or data.get("started_at"),
            raw=dict(data),
        )

    @property
    def repo(self) -> str | None:
        if self.issue and "#" in self.issue:
            return self.issue.split("#", 1)[0]
        return None


@dataclass(frozen=True)
class ResultRecord:
    """One job's result record (the runner's terminal stamp)."""

    job_id: str
    status: str
    exit_code: int | None = None
    reason: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            job_id=str(data.get("id", "")),
            status=str(data.get("status", "")),
            exit_code=data.get("exit_code"),
            reason=data.get("reason"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
            raw=dict(data),
        )

    @property
    def succeeded(self) -> bool:
        return self.status == "succeeded"


@dataclass(frozen=True)
class StagedEntry:
    """One entry of the queue's staged registry, in the record
    shape the queue's staging surface writes."""

    id: str
    title: str
    staged_at: str | None
    priority: int | None = None
    status: str = "staged"          # staged | dispatched | withdrawn
    issue: str | None = None
    job_id: str | None = None       # set when dispatched
    submitted_by: str | None = None
    kind: str | None = None
    args: tuple = ()
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            staged_at=data.get("staged_at"),
            priority=data.get("priority"),
            status=str(data.get("status", "staged")),
            issue=data.get("issue"),
            job_id=data.get("job_id"),
            submitted_by=data.get("submitted_by"),
            kind=data.get("kind"),
            args=tuple(data.get("args") or ()),
            raw=dict(data),
        )

    @property
    def standing(self) -> bool:
        """Staged and not yet dispatched/withdrawn: queued work."""
        return self.status == "staged"

    @property
    def route(self) -> str | None:
        """The entry's declared route (the queue record's field,
        read from the raw entry — the feeder's own declared field)."""
        return self.raw.get("route")

    @property
    def class_effective(self) -> str | None:
        """The entry's lane stamp (cpu / gpu), read from the raw
        entry — the queue client's stage-time derivation."""
        return self.raw.get("class_effective")

    def as_job(self) -> JobRecord:
        """The entry in job shape, for class derivation."""
        return JobRecord(
            id=self.id, title=self.title,
            submitted_by=self.submitted_by, kind=self.kind,
            created_at=self.staged_at, priority=self.priority,
            issue=self.issue, args=self.args, raw=self.raw)
