"""The read-only posture's stated forms for the status, flow, watch, sweep, signal and slice groups."""
from __future__ import annotations

from .forms import (
    READ,
    READ_FORM,
    STAND_DOWN,
    GATE,
    HANDLER,
    DEFERRED,
    Entry,
    _form,
    _down,
    _handler,
    _DRY,
    _NO_SAVE,
    _SAVE_FORM,
    _DRY_FORM,
    _ACTION_DRY_FORM,
)


LATE: dict[str, Entry] = {
    # status — the packet takes its read form in its handler
    # (issue #944); the claim family stands down in theirs.
    # populate and bot-status honour --dry-run; friction-scrape
    # writes only its record acts, so its read form is the
    # scrape with them cleared. The file writers and the
    # declared-check executor stand down.
    "status bot-status": _form(_DRY, _DRY_FORM),
    "status claim": _handler(STAND_DOWN),
    "status claims-event": _handler(STAND_DOWN),
    "status claims-sweep": _handler(STAND_DOWN),
    "status friction-scrape": _form(
        (("record", None), ("record_fired", False)),
        "the scrape, without its records",
    ),
    "status generate": _down(
        "The status generate surface", "its report file write"
    ),
    "status issue-event": _handler(STAND_DOWN),
    "status issue-route": _handler(STAND_DOWN),
    "status issue-sort": _handler(STAND_DOWN),
    "status landing-check": _down(
        "The landing-check surface",
        "its execution of the tree's declared checks",
    ),
    "status packet": _handler(READ_FORM),
    "status populate": _form(_DRY, _DRY_FORM),
    "status pr-sweep": _handler(STAND_DOWN),
    "status record-append": _down(
        "The record-append surface", "its append to the record file"
    ),
    "status seat-span": _down(
        "The seat-span surface", "its append to the seat-span store"
    ),
    "status report": _down(
        "The status report surface", "its report generation"
    ),
    # flow — the step executors write their run records and the
    # steps' own acts; no read form stands for an execution.
    "flow gather": _down(
        "The flow gather surface", "its step execution and run record"
    ),
    "flow implement": _down(
        "The flow implement surface", "its step execution"
    ),
    "flow prove": _down(
        "The flow prove surface", "its step execution and verdict records"
    ),
    "flow review": _down(
        "The flow review surface", "its step execution and run record"
    ),
    "flow understand": _down(
        "The flow understand surface", "its step execution"
    ),
    # watch — register, unregister, reconcile, queue and serve
    # write the watch state; land writes the state and the
    # sink and performs the merge itself; label-check and
    # reconcile-act stand down in their handler (issue #944).
    "watch label-check": _handler(STAND_DOWN),
    "watch land": _down(
        "The watch land surface", "its landing and watch-state writes"
    ),
    "watch queue": _down("The watch queue surface", "its watch-state writes"),
    "watch reconcile": _down(
        "The watch reconcile surface", "its watch-state writes"
    ),
    "watch reconcile-act": _handler(STAND_DOWN),
    "watch reconcile-course": _handler(STAND_DOWN),
    "watch register": _down(
        "The watch register surface", "its watch registration"
    ),
    "watch serve": _down(
        "The watch serve surface", "its server and watch-state writes"
    ),
    "watch unregister": _down(
        "The watch unregister surface", "its watch-state writes"
    ),
    # sweep — surface is wired in its handler (a dry run runs;
    # the rest stands down). The retire family writes: act and
    # restore move directories, and verify's origin fetch is
    # the write its classification names — its --no-fetch form
    # remains a caller's choice on an acting tree, and the
    # posture takes the named stand-down, as ACCESS takes the
    # same safe direction.
    "sweep retire-act": _down(
        "The retire-act surface", "its moves into the trash store"
    ),
    "sweep retire-restore": _down(
        "The retire-restore surface", "its moves out of the trash store"
    ),
    "sweep retire-verify": _down(
        "The retire-verify surface", "its origin fetch"
    ),
    "sweep surface": _handler(STAND_DOWN),
    # signal — the journal writers stand down; board-reconcile
    # writes only under --apply, so its read form is the
    # reconcile read with the apply cleared; token's issue and
    # revoke write, its list reads and proceeds per call.
    "signal board-reconcile": _form(
        (("apply", False),), "the reconcile read, unapplied"
    ),
    "signal figcheck": _form(
        (("apply", False),), "the figure reconciliation read, unapplied"
    ),
    "signal merge-regen": _form(
        (("apply", False),), "the merge regeneration read, unapplied"
    ),
    "signal adapter": _down(
        "The signal adapter surface", "its journal append and cursor-state writes"
    ),
    "signal adopt-schema": _down(
        "The signal schema-adoption surface",
        "its schema application and schema_standings write",
    ),
    "signal capture-review": _down(
        "The signal capture-review surface", "its capture-set writes"
    ),
    "signal emit": _down(
        "The signal emit surface", "its append to the emissions file"
    ),
    "signal populate": _down(
        "The signal populate surface",
        "its corpus pull's writes to the domain tables",
    ),
    "signal privacy": _down(
        "The signal privacy surface", "its marks-file write"
    ),
    "signal publish": _down(
        "The signal publish surface", "its append to the journal"
    ),
    "signal queue-run": _down(
        "The signal queue-run surface", "its runner's admissions and job starts"
    ),
    "signal queue-submit": _down(
        "The signal queue-submit surface", "its job-record and journal writes"
    ),
    "signal relay-answer": _down(
        "The signal relay-answer surface", "its answer write to the entry's row"
    ),
    "signal relay-ask": _down(
        "The signal relay-ask surface",
        "its entry write and its flag writes on the asker's row",
    ),
    "signal serve": _down(
        "The signal serve surface", "its server and journal writes"
    ),
    "signal setup": _down(
        "The signal setup surface", "its deployment lay-down"
    ),
    "signal staffing": _down(
        "The signal staffing surface",
        "its journal append and episode-state writes",
    ),
    "signal token": _down(
        "The signal token surface", "its token issue and revocation"
    ),
    "signal worktrees": _down(
        "The signal worktrees surface", "its pool acts' tree and journal writes"
    ),
    # slice — the worker protocol's writers: open creates a
    # worktree and seeds its card, start and plan write the
    # card, adjust writes the card and its delta log, expand
    # writes the packet. ACCESS rules the standing forms
    # writes outright (plan's and adjust's --dry-run and
    # expand's --check are callers' choices on an acting
    # tree, as sweep retire-verify's --no-fetch is), so no
    # read form stands under the posture and each stands
    # down by name. About reads and stands in ACCESS's read
    # set, not here.
    "slice adjust": _down(
        "The slice adjust surface", "its card and delta-log writes"
    ),
    "slice commit": _down(
        "The slice commit surface", "its git commit writes"
    ),
    "slice py": _down(
        "The staged script runner", "its script runs and cleanup"
    ),
    "slice gather-pick": _down(
        "The gather picker", "its card and delta-log writes"
    ),
    "slice references": _down(
        "The reference grant surface", "its grant and export writes"
    ),
    "slice expand": _down(
        "The slice expand surface", "its packet writes"
    ),
    "slice open": _down(
        "The slice open surface", "its worktree creation and card writes"
    ),
    "slice plan": _down("The slice plan surface", "its card writes"),
    "slice start": _down("The slice start surface", "its card writes"),
}
