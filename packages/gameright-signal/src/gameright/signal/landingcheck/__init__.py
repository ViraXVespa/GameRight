"""The landing-completeness check (issue #1329): the pickup
rule as a standing reconciler class, in the triage flags'
own form.

The pickup rule (the Author, 2026-12-18) makes a landing
include its pickup in the act — the seat's worktree removed,
its local branch deleted, on whichever machine the work ran —
and bounds it: nothing is deleted that is not verifiably
landed, and anything unlanded is named, never removed. As a
discipline desks remember, its misses accumulate unread and
become false state: the type failure stands on the record —
the laptop queue's orphan temp pairs once read as a live GPU
tenant by the tenancy signal. GR #1295 cured the spill's own
scraps in its completion act; this module is the standing net
behind every landing: on the reconciler's cycle, each house
clone's worktrees and local branches are judged against the
board, and the judgment is mechanical.

The judgment, per scrap (a worktree, a local branch, or a
branch standing in its worktree — one record per branch):

- ``sweep`` — its PR stands **merged** on the board, read in
  the acting cycle, and the merge stands past the landing
  grace (one cycle interval: a seat's own pickup act, which
  the rule makes part of its landing, completes inside it;
  the presumption is named in issue #1329's landing record).
  The scrap is the exact class the rule names, and the
  machinery removes it under git's own refusal discipline —
  a worktree is removed without force (a dirty or locked
  worktree refuses, and stands), a branch is deleted with
  ``-d`` (git itself refuses a branch its ancestry does not
  prove landed). A sweep the discipline refuses becomes a
  flag instead, with the refusal as its reason.
- ``flag`` — a merged PR's scrap the sweep could not take.
  One form, ``landing-merged-standing``, in the family's
  hyphenated vocabulary beside ``grouping-no-milestone`` and
  the roadmap forms: a journal event per episode under the
  family's kind ``triage.flagged``, latched through the
  sustained-condition primitive, routed to the clone's owning
  desk and the orchestrator.
- ``named`` — everything else, named in the cycle's record
  with its state and never removed: a PR standing open, a PR
  closed unmerged, no PR standing for the branch, a PR read
  refused, a merge inside the grace, a detached worktree, a
  clone's primary checkout. Landed state is proven by the
  board or the scrap is not touched — a desk's claim that it
  picked up is not the evidence; the PR's state is.

This module holds the judgment and the emission, pure: the
caller (the deployment runner) gathers the clone records and
the board's PR reads, performs the sweeps, and persists the
latch. The laptop side's queue scraps stand under GR #1295's
own pickup forms; this class's read reaches the clones
standing on the reconciler's own machine, and the caller's
cycle record names that reach rather than claiming more.
"""
from __future__ import annotations
from .flags import (
    LandingEmission,  # noqa: F401
    LandingFlag,  # noqa: F401
    emit_landing_flags,  # noqa: F401
    merged_standing_flag,  # noqa: F401
)
from .scraps import (
    CLOSED,  # noqa: F401
    Disposition,  # noqa: F401
    FORM_MERGED_STANDING,  # noqa: F401
    INGRESS,  # noqa: F401
    KIND,  # noqa: F401
    LANDING_FORMS,  # noqa: F401
    MERGED,  # noqa: F401
    NAMED,  # noqa: F401
    NONE,  # noqa: F401
    OPEN,  # noqa: F401
    SWEEP,  # noqa: F401
    ScrapRecord,  # noqa: F401
    UNREADABLE,  # noqa: F401
    judge_scraps,  # noqa: F401
)
