from __future__ import annotations
from ..envelope import Event, make_event
from .model import DIVERGED, FigDivergence, FigcheckEvaluation, INGRESS, QUEUE_READABLE, QUEUE_UNREADABLE


def divergence_event(divergence: FigDivergence, now: float) -> Event:
    """One ``reconcile.diverged`` for a standing divergence:
    the figure, the derived value, and the primary value
    carried in its refs (the envelope's stored record), with
    the reading whole in its source record."""
    return make_event(
        DIVERGED,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"reconcile:{divergence.figure}:{divergence.fingerprint}",
        source_record={
            "figure": divergence.figure,
            "derived": divergence.derived,
            "primary": divergence.primary,
            "detail": divergence.detail,
            "fingerprint": divergence.fingerprint,
        },
        ingress=INGRESS,
        refs={"figure": divergence.figure,
              "derived": divergence.derived,
              "primary": divergence.primary,
              "fingerprint": divergence.fingerprint},
        summary=(f"Figure reconciliation: {divergence.figure} "
                 f"diverges — {divergence.detail} (GR #1539)."),
    )


def queue_unreadable_event(error: str, now: float) -> Event:
    """The queue read's failure, standing in the journal: the
    fold's channel read follows it (the tenant is unknown,
    never idle) until a readable read lands."""
    return make_event(
        QUEUE_UNREADABLE,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"gpu-queue:unreadable:{int(now // 3600)}",
        source_record={"error": error},
        ingress=INGRESS,
        refs={"error": error},
        summary=(f"GPU queue unreadable: {error} — the "
                 f"channel's tenant is unknown, not idle "
                 f"(GR #1541)."),
    )


def queue_readable_event(now: float) -> Event:
    """The queue read's recovery, closing an unreadable stand."""
    return make_event(
        QUEUE_READABLE,
        occurred_at=now,
        observed_at=now,
        provenance="derived",
        source_key=f"gpu-queue:readable:{int(now // 60)}",
        source_record={"recovered": True},
        ingress=INGRESS,
        refs={},
        summary="GPU queue readable: the read recovered (GR #1541).",
    )


def figcheck_events(evaluation: FigcheckEvaluation, *, now: float,
                    previous_queue_state: str | None = None
                    ) -> list[Event]:
    """The cycle's whole emission: the corrections, one
    divergence event per standing divergence, and the queue
    read's own standing (its failure, or its recovery after
    one). The pass writes no receipt for its own cycle
    (GR #1728, the receipts rule): a cycle is a successful
    firing whatever it finds — its findings stand in their
    own events above, and the cycle itself stands untracked,
    its trace the journal's history of what it wrote."""
    events: list[Event] = list(evaluation.corrections)
    events.extend(divergence_event(d, now)
                  for d in evaluation.divergences)
    if evaluation.queue_state == "unreadable":
        events.append(queue_unreadable_event(evaluation.queue_error, now))
    elif previous_queue_state == "unreadable":
        events.append(queue_readable_event(now))
    return events
