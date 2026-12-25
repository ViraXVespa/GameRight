"""The landing queue (issue #745): the watcher's
ordering half, and the attribution of reds before
they are taxed.

The watcher of the #654 family already reconciles:
a settled-green PR that main has moved under is
repaired by the system, and flags fire only for
valid issues. What it never stated is the
order landings are taken in, and whose a red is.
Desks landing several ready PRs took them in
whatever order they were noticed, and a red that
main already carried was taxed to every landing
that met it — the shape ADE's land stage answers
with its standing residuals card (prior art, MIT;
docs/credits.md), carried there on one machine's
local trunk, with a trunk reset as its cure.

The shape here is fitted to how this house lands —
through GitHub PRs under branch protection, where
a reset of the shared trunk is a force-push and is
not ours to perform:

- **The queue.** Landings that stand ready are
  taken one at a time in a stated order — the
  order their watches stand registered. Exactly one
  landing is named next; every other ready standing
  is provisional, re-read after the landing ahead
  of it lands, because a landing moves the base
  every later standing was earned against. A PR
  that is not ready is named with its standing and
  its remedy, and blocks nothing: the queue
  proceeds past it to the next ready landing.
- **Attribution before tax.** A red is attributed
  before it is taxed: a failing run that also
  fails on the base branch's own settled head is
  red on main too, and is carried to the repo's
  one standing residuals item instead of being
  taxed to the PR or the landing that met it. A
  red whose failing runs all carry stands
  attributed, not owned. The residuals item is a
  record in the watch state: runs arrive with the
  head they were first seen failing at, and clear
  when a later settled read of main no longer
  fails them — the fix landed forward, which is
  the honest equivalent of ADE's reset: the
  landing is named, the residual is filed, the
  fix lands forward.
- **Reads, judged fresh.** Like the reconciler,
  the queue judges saved reads — one check-runs
  read per registered PR, an optional saved PR
  read beside it, and a read of the base branch's
  head — through the same verdict core, so a
  verdict means the same thing whichever door
  judged it. The settled events a read fires are
  the watcher's own, deduped as everywhere; the
  queue adds its stated forms beside them.

The core below is pure over the state and the
reads; the handler is the thin door. Nothing here
merges, pushes or lands: the queue states
the order and the attribution, and the desk (or
the reconcile act, for the held case) does the
landing."""
from __future__ import annotations
from .main import (
    RESIDUAL_CARRIED,  # noqa: F401
    RESIDUAL_CARRIED_REMEDY,  # noqa: F401
    RESIDUAL_CARRIED_TITLE,  # noqa: F401
    RESIDUAL_CLEARED,  # noqa: F401
    RESIDUAL_CLEARED_TITLE,  # noqa: F401
    main_fact,  # noqa: F401
    main_standing,  # noqa: F401
    note_main,  # noqa: F401
)
from .queue import queue  # noqa: F401
from .residuals import (
    attribute,  # noqa: F401
    note_residuals,  # noqa: F401
    pr_standing,  # noqa: F401
    queue_order,  # noqa: F401
    residuals_item,  # noqa: F401
)
