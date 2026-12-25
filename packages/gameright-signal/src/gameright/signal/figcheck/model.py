from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field

from ..envelope import Event

#: The divergence event: one per figure per distinct state,
#: its source key carrying the fingerprint, so a standing
#: divergence re-derived next cycle dedupes at the journal
#: and a changed one fires afresh.
DIVERGED = "reconcile.diverged"


RETRACTED = "gpu.job_retracted"


QUEUE_UNREADABLE = "gpu.queue_unreadable"


QUEUE_READABLE = "gpu.queue_readable"


INGRESS = "figcheck"


#: The retraction age: a record-standing job with no queue
#: record anywhere is retracted only once its last journal
#: movement stands older than this. The queue's reads cycle
#: in minutes; an hour is far past any read's lag, and the
#: census's ghost stood ten hours.
RETRACT_AFTER = 3600.0


@dataclass
class FigDivergence:
    """One figure's divergence: the figure, the served
    (derived) value, the primary value, and the reading in
    words. The fingerprint is the judged state, in the flag
    family's discipline: a changed state is a new firing."""

    figure: str
    derived: object
    primary: object
    detail: str
    fingerprint: str = ""

    def __post_init__(self) -> None:
        if not self.fingerprint:
            text = "|".join([
                self.figure,
                json.dumps(self.derived, sort_keys=True, default=str),
                json.dumps(self.primary, sort_keys=True, default=str),
            ])
            self.fingerprint = hashlib.sha1(
                text.encode("utf-8")).hexdigest()[:12]


@dataclass
class FigcheckEvaluation:
    """One cycle's reading: the divergences standing, the
    correction events the queue figures earned, and the queue
    read's own state (``readable`` / ``unreadable``)."""

    divergences: list[FigDivergence] = field(default_factory=list)
    corrections: list[Event] = field(default_factory=list)
    queue_state: str = "readable"
    queue_error: str = ""
    snapshot: object = None

    @property
    def outcome(self) -> str:
        return "delivered" if (self.divergences or self.corrections) \
            else "quiet"
