"""The standing figure reconciliation pass (GR #1539–#1542).

The chain-derivation census of 2026-12-20 found the served
record's figures diverging from their primaries across four
families, reconciled against those primaries by nothing: a
worker standing twice under two ids, job holders counted
over jobs the queue had already closed, a GPU tenant standing
as running ten hours after the queue closed it, and the
journal node's count reading its window as its length.

The derivations' cures stand in the fold and the view. This
module is the watch over them: on the deployment's own cycle
it compares each served figure against its primary derivation
— the runtime's live seat record for the worker set, the
queue's own snapshot for the job holders and the GPU tenant,
the journal's own count for the journal figure — and a
divergence becomes a journal event of its own
(``reconcile.diverged``, naming the figure, the derived
value, and the primary value), so divergence is a signal its
consumer reads as it happens, not a census finding. The
pass writes no receipt for its own cycle (GR #1728, the
receipts rule): the cycle's outcomes are successes — its
findings stand in their own events, and the failed readings
stand in theirs (``gpu.queue_unreadable``) — and a
successful firing stands untracked.

For the queue figures the pass also carries the correction:
a job the record holds open that the queue's snapshot holds
terminal earns the queue adapter's own terminal event (the
adapter's source key, so the adapter's later derivation of
the same terminal dedupes to one), and a job the record holds
open that no queue record anywhere names earns a
``gpu.job_retracted`` once its last journal movement stands
older than the retraction age — a job younger than that may
simply not have been read into the snapshot yet, and the
pass retracts nothing on a guess.

A figure whose primary cannot be read is named, never
improvised around: a failed queue read marks the tenant and
the holders *unreadable* (a ``gpu.queue_unreadable`` event
stands in the journal, and the fold's read of the channel
follows it until a ``gpu.queue_readable`` lands), and the
workers and journal figures compare only against reads the
pass actually took.
"""
from __future__ import annotations
from .model import (
    DIVERGED,  # noqa: F401
    FigDivergence,  # noqa: F401
    FigcheckEvaluation,  # noqa: F401
    INGRESS,  # noqa: F401
    QUEUE_READABLE,  # noqa: F401
    QUEUE_UNREADABLE,  # noqa: F401
    RETRACTED,  # noqa: F401
    RETRACT_AFTER,  # noqa: F401
)
from .evaluation import (
    evaluate_figcheck,  # noqa: F401
)
from .events import (
    divergence_event,  # noqa: F401
    figcheck_events,  # noqa: F401
    queue_readable_event,  # noqa: F401
    queue_unreadable_event,  # noqa: F401
)
