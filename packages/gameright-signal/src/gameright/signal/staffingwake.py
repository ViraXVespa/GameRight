"""The staffing consumer's feed read (issue #1309): which
journal events become wakes to the owning desk, and what a
wake carries.

The deliveries this house already makes stop one leg short.
The staffing runner's firings and the shadow assigner's
comparisons append to the inbox of record and stand there —
its own docstring names the missing leg: no consumer carries
them onward to desk chats. The queue adapter journals a failed
job (`gpu.job_failed`) and the reconciler journals a worker-set
divergence (GR #1285's flags, in the one `triage.flagged`
family), and both likewise reach nobody. Staffing still runs
on desk attention: a desk re-staffs, reads a failure, or cures
a divergence only when a turn happens to run — the refill
failure of 2026-12-19 (a GPU pilot's failure record unread
from 21:22 to 02:16 while the lane stood idle) is the type
case, and it recurs overnight and after replacements.

This module is the feed half of the consumer that closes the
leg: a pure read from one journal event (in the journal's
serialized shape) to the wake it calls for, or none. The
standing consumer beside the deployment (the router's proven
form — LISTEN-woken with a catch-up pass, write-before-deliver)
applies this read to the journal's stream, publishes each wake
as a `staffing.wake` journal event, appends its signal line to
the inbox of record, and per-desk hooks in the wiring-fired
form carry the wake from the journal to the owning desk's
chat. The wake is a notification, never a dispatch: the desk
wakes with the record in hand and its own judgment intact.

The feeds, as they stand:

- **A queue job finished failed** (`gpu.job_failed`) wakes the
  desk the queue poller denominated on the event (its
  `sub_contact`, from the deployment's desk map). A job nothing
  denominates stays unattributed — honest, never guessed — and
  its wake routes to the fallback desk, named unattributed in
  its refs and its summary.
- **A worker-set divergence flag** wakes its desk. The kind
  agreement with GR #1285 stands in `workerset.py`'s own words
  — the flags share the one `triage.flagged` family with the
  board flags "so the staffing consumer (issue #1309)
  subscribes to one vocabulary" — and the discriminator is the
  flag's form: the workerset forms imported below, whose refs
  carry the seat's canonical id (`worker`), the form (`flag`),
  and the owning desk (`desk`). A board flag — an issue's
  triage decay — is not a staffing wake and plans none.

**A finished worker wakes its desk carrying the declared
successor.** The declaration is GR #1187's, read by
``successorwake.plan_successor_wake`` (``read_declaration``,
and the standing order's head when the declaration names
that record). This function joins that feed when the caller
hands the face texts; with none handed, a finish plans no
wake — the declaration is not invented.

The fallback desk is main's chat under its standing name: the
board router's named fallback, never a silent drop — an event
this read routes always lands somewhere named.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .flagemit import KIND as FLAG_KIND
from .queue_adapter import JOB_FAILED
from .router import ORCHESTRATOR
from .workerset import (
    DESK_NO_JOURNAL,
    OUT_OF_ORDER_FILL,
    REPORTED_STALL,
    SEAT_DUPLICATED,
    SEAT_NO_RECORD,
    STANDING_NO_SEAT,
)

#: The wake's own journal kind: one event per wake, published
#: by the consumer, standing on the page's record like any
#: other signal.
WAKE_KIND = "staffing.wake"

#: The feeds, named for the wake's refs and the consumer's
#: status record.
FEED_JOB_FAILED = "job-failed"
FEED_DIVERGENCE = "divergence"

#: The flag forms that are worker-set divergences (GR #1285),
#: beside the board flags' forms in the one `triage.flagged`
#: family. Imported from `workerset` so the vocabulary stands
#: in one place — the agreement the two builds struck.
WORKERSET_FLAG_FORMS = frozenset({
    STANDING_NO_SEAT,
    SEAT_NO_RECORD,
    SEAT_DUPLICATED,
    DESK_NO_JOURNAL,
    OUT_OF_ORDER_FILL,
    REPORTED_STALL,
})

#: The desk an unattributed wake routes to, under its standing
#: name; its inbox receiver is the orchestrator's.
FALLBACK_DESK = "Main Chat"


@dataclass
class Wake:
    """One wake to one desk: the feed that raised it, the desk
    it routes to, whether that desk was denominated on the
    source event or the fallback took it, the plain summary the
    desk reads, and the refs the wake's journal event and inbox
    signal both carry. `source_key` is the wake's identity —
    the journal dedupes on it and the consumer's outbox keys on
    it, so a re-read never delivers twice."""

    feed: str
    desk: str
    attributed: bool
    summary: str
    refs: dict = field(default_factory=dict)
    source_key: str = ""

    @property
    def receiver(self) -> str:
        """The inbox receiver: a desk under its own name, the
        fallback under the orchestrator's (the staffing signals'
        standing form)."""
        return ORCHESTRATOR if self.desk == FALLBACK_DESK else self.desk


def _job_id(source_key: str) -> str:
    """The job's id from the queue adapter's source key
    (`gpu-queue:job:<id>:result:<stamp>`); empty when the key
    does not carry it in that form."""
    parts = (source_key or "").split(":")
    if len(parts) >= 3 and parts[0] == "gpu-queue" and parts[1] == "job":
        return parts[2]
    return ""


def _identity(event: dict) -> str:
    return (event.get("event_id")
            or f"{event.get('source_key')}|{event.get('occurred_at')}")


def plan_wake(event: dict, *, face_texts=None,
              standing_head=None) -> Wake | None:
    """The wake one journal event calls for, or None.

    `event` is the journal's serialized envelope (the shape the
    tail serves and the LISTEN consumers read). A wake's refs
    carry the source event's identity whole — its type, event
    id, and source key — plus the feed's own facts, so the desk
    reads the record from the wake without a second hunt.
    """
    etype = event.get("type") or ""
    if etype == "worker.finished":
        from .successorwake import plan_successor_wake
        return plan_successor_wake(
            event, face_texts=face_texts, standing_head=standing_head)
    refs_in = event.get("refs") or {}
    summary = (event.get("summary") or "").strip()
    base_refs = {
        "source_type": etype,
        "source_event": event.get("event_id") or "",
        "source_key": event.get("source_key") or "",
    }

    if etype == JOB_FAILED:
        desk = (event.get("sub_contact") or "").strip()
        attributed = bool(desk)
        if not attributed:
            desk = FALLBACK_DESK
            summary = (f"{summary} (unattributed — no desk "
                       f"denominates the job; routed to main)")
        refs = dict(base_refs)
        refs.update({
            "job": _job_id(event.get("source_key") or ""),
            "result_status": refs_in.get("result_status"),
            "reason": refs_in.get("reason"),
        })
        return Wake(feed=FEED_JOB_FAILED, desk=desk,
                    attributed=attributed, summary=summary,
                    refs=refs,
                    source_key=f"staffing-wake:{_identity(event)}")

    if etype == FLAG_KIND:
        form = refs_in.get("flag") or ""
        if form not in WORKERSET_FLAG_FORMS:
            return None  # a board flag: triage's traffic, not a wake
        desk = (refs_in.get("desk")
                or event.get("sub_contact") or "").strip()
        attributed = bool(desk)
        if not attributed:
            desk = FALLBACK_DESK
            summary = (f"{summary} (the flag names no desk; "
                       f"routed to main)")
        refs = dict(base_refs)
        refs.update({
            "flag": form,
            "worker": refs_in.get("worker") or "",
            "fingerprint": refs_in.get("fingerprint") or "",
        })
        return Wake(feed=FEED_DIVERGENCE, desk=desk,
                    attributed=attributed, summary=summary,
                    refs=refs,
                    source_key=f"staffing-wake:{_identity(event)}")

    return None


def write_wake_delivery(store, wake: Wake, *, at: float) -> int:
    """The wake's delivery in the re-derived form (GR #1565):
    one row in the typed store's deliveries table, addressed
    to the wake's desk, carrying the wake's summary and refs
    whole. The journal event and the inbox signal the
    consumer already writes stand as they are; the row is
    the carrier the desk's wake hook reads, and the wake's
    source_key rides its refs so a re-read of the same
    source event keys to the same delivery fact."""
    from .deliveries import deliver

    refs = dict(wake.refs)
    refs["feed"] = wake.feed
    refs["source_key"] = wake.source_key
    refs["attributed"] = wake.attributed
    return deliver(store, desk=wake.desk, kind="staffing.wake",
                   summary=wake.summary, refs=refs, at=at)
