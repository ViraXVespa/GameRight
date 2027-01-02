"""Consumption (GR #1768): the standing consumers
re-homed onto the settled SQL design's native shape —
wake-and-reread.

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper). Its consumption
form is the one the Surface Realizer's shape already
proved in the journal layer (GR #1725, as the design
records: the form "survives nearly whole in this
shape"): a consumer LISTENs on the design's channels;
a notice wakes it; it re-reads current state through
the read layer's views and acts. What the journal
layer carried as machinery — the seq cursor, the delta
read, the poll standing behind the push — has no
successor here, because the need it answered does not
stand in this layer: the notice is stated with
the row it names (the write side, GR #1765), the state
it names stands current in the tables, and a consumer
that slept through a burst re-reads the standing state
the burst left, not a replay of it. There is no
cursor to keep and no interval to poll on: silence
wakes nothing, and a consumer with nothing pending
does nothing.

**GR #1757's intent lands here.** The Realizer's
standing form in this layer is the wake form by
construction: no consumer's form is organized around a
backend bound, no pushless-journal refusal stands
anywhere in this layer, and no polled cycle stands as
any consumer's default posture — the layer is the
PostgreSQL system's, and the wake is simply what its
consumers do. GR #1757 closes on this build's landing
with the tie on its face; the journal layer's Realizer
stands as the old layer's code until the cutover
retires it, its refusal the old layer's own.
"""
from __future__ import annotations
from .assignment import AssignmentConsumer  # noqa: F401
from .board import BoardRouter  # noqa: F401
from .compose import CompositionConsumer  # noqa: F401
from .course import CourseConsumer  # noqa: F401
from .disposal import WakeDisposalConsumer  # noqa: F401
from .notices import (
    BoardRouteRefused,  # noqa: F401
    CLAIMS,  # noqa: F401
    ConnectionRestandFailed,  # noqa: F401
    DESIGN,  # noqa: F401
    DOMAIN,  # noqa: F401
    DeadLetter,  # noqa: F401
    Notice,  # noqa: F401
    NoticeListener,  # noqa: F401
    WakeReread,  # noqa: F401
)
from .areawake import AreaWakeConsumer  # noqa: F401
from .coursewake import CourseWakeConsumer  # noqa: F401
from .document import DocumentConsumer  # noqa: F401
from .reconcile import DomainReconciler  # noqa: F401
from .refill import RefillConsumer  # noqa: F401
from .results import (
    AreaWakeResult,  # noqa: F401
    AssignmentResult,  # noqa: F401
    ComposeResult,  # noqa: F401
    ConditionRouteResult,  # noqa: F401
    Correction,  # noqa: F401
    CourseResult,  # noqa: F401
    CourseWakeResult,  # noqa: F401
    DisposalResult,  # noqa: F401
    DocumentResult,  # noqa: F401
    LandingResult,  # noqa: F401
    ObservedDisposal,  # noqa: F401
    PRIORITY_LABELS,  # noqa: F401
    ReconcileResult,  # noqa: F401
    RefillResult,  # noqa: F401
    Refilled,  # noqa: F401
    RevivalResult,  # noqa: F401
    RouteResult,  # noqa: F401
    SweepResult,  # noqa: F401
    Unfilled,  # noqa: F401
    WakeDisposition,  # noqa: F401
    WiringResult,  # noqa: F401
)
from .sweep import SweepConsumer  # noqa: F401
from .wiring import WiringConsumer  # noqa: F401
