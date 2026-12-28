"""The Surface Adapter (GR #1723): one app per surface, its
governing logics uniform, its surface difference carried
entirely by swappable drivers on both sides of the journal.

The design of record (GR #1721), in the Author's distillation:

    Surface Input -> Made ingestible -> Logged to Journal
    Journal Event -> Made ingestible -> Surface Processes NOTIFY

    The Made Ingestible step is the swappable drivers.

This module is the app. It owns the governing logics every
surface shares and none of its logic knows which surface it
serves:

- **the poll cycle's shape** — read the surface's input past
  the kept cursor, make each record ingestible, dedupe on
  the event's source identity within the process, append to
  the journal where a journal stands attached;
- **the cursor's keeping** — the frontier is the app's
  state, advanced only over the ground a read returned, and
  carried in a JSON shape so a process can persist it beside
  its deployment and resume where it stopped;
- **the notify cycle's shape** — a journal event is made
  ingestible by the surface's realization driver and, where
  a delivery stands attached, delivered in the notice form,
  its accompanying fields riding the notice whole.

A driver knows one surface. An ingestion driver reads its
surface's input and makes each record an envelope event; a
realization driver makes a journal event into the surface's
notice. A surface may carry either half or both. A new
surface is added by writing its drivers and registering
their factory in ``DRIVER_FACTORIES`` — never by forking
this app (the card's acceptance, in executable form).

The first driver set is Muse's (``musedriver``); the
Grok Build set (``grokdriver``, GR #1749) stands
registered beside it, carrying the ingestion half. The
Monitor's ingestion logic (GR #1724) builds on the
ingestion driver's shape; the Realizer's response machinery
(GR #1725) builds on the notice form — its journal-fed
form stood in ``surfacerealizer``, retired with the
journal read path (GR #2212). This module carries the
app and the interface both halves stand on.
"""
from __future__ import annotations
from .cli import (
    _load_cursor,  # noqa: F401
    _save_cursor,  # noqa: F401
    main,  # noqa: F401
)
from .drivers import (
    DRIVER_FACTORIES,  # noqa: F401
    DRIVER_SETUPS,  # noqa: F401
    driver_setup,  # noqa: F401
    known_surfaces,  # noqa: F401
    IngestionDriver,  # noqa: F401
    RealizationDriver,  # noqa: F401
    SurfaceAdapter,  # noqa: F401
    adapter_for,  # noqa: F401
    register_driver,  # noqa: F401
)
from .notices import (
    ACCOMPANYING_FIELDS,  # noqa: F401
    SurfaceNotice,  # noqa: F401
    accompanying_fields,  # noqa: F401
)
