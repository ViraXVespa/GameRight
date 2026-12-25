"""The closing derivation (GR #1419): an open worker record
whose work the board shows finished receives its closing
event in the journal, on the board reconciler's cycle.

The occasion is the census on GR #1419's face: desk workers
whose finish was never emitted stand open in the fold
forever — the work completed, its issue closed, and the
record dissolved only into the stale count, which is the
symptom's display, not a cure. The reconciler family
already carries its derivations in the journal rather than
on faces (GR #1368's flags); this module is the same form
for the worker lifecycle: on its cycle the reconciler reads
the standing state record (the fold's own output, the
#1260 form), finds the desk workers' open lifecycles whose
item the board shows closed or merged, and appends a
derived ``worker.finished`` for each — provenance
``derived``, ingress ``reconciler`` — keyed to the same
item and worker, so the fold closes the lifecycle by its
own matching, in the act, not by aging.

The stated form:

- **Candidates.** A worker record standing open, not a job
  holder (a job holder's standing comes from queue jobs and
  stands as designed — the correction on #1419's face), with
  a lifecycle whose last movement is a start, keyed by an
  item that is not a queue job. A ref-less lifecycle names
  no item the board can be asked about and is not a
  candidate: the derivation closes named work, it does not
  guess.
- **The board is the judge.** An item's state is read from
  the board by the caller (``state_of``: an issue's or a
  pull request's state, in the board's own words — OPEN,
  CLOSED, MERGED). Only CLOSED and MERGED derive a closing;
  an open item, or a state the read cannot name, derives
  nothing.
- **The closing event.** One per lifecycle, its source key
  the lifecycle's identity (desk, worker, item, and the
  lifecycle's start moment as the fold recorded it), so a
  cycle that re-derives a closing the journal already holds
  appends a duplicate the journal itself refuses — the
  derivation is idempotent across cycles and restarts.
- **Emission is the caller's act.** This module computes;
  the reconciler's cycle appends, in its write-before-
  deliver form, and reports the closings in its cycle's own
  record.
"""
from __future__ import annotations
from .board import (
    CLOSING_STATES,  # noqa: F401
    INGRESS,  # noqa: F401
    PROVENANCE,  # noqa: F401
    closing_event,  # noqa: F401
    derive_closings,  # noqa: F401
    open_candidates,  # noqa: F401
)
from .gpu import (
    TERMINAL_QUEUE_STATES,  # noqa: F401
    derive_gpu_closings,  # noqa: F401
    gpu_closing_event,  # noqa: F401
    queued_candidates,  # noqa: F401
)
