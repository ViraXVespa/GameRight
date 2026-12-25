from __future__ import annotations


GREEN_CONCLUSIONS = ("success", "skipped", "neutral")


EVENT_KIND = "watch-event"


EVENT_VERSION = 1


UNMERGEABLE = "green-unmergeable"


UNMERGEABLE_TITLE = "green, unmergeable: main moved"


UNMERGEABLE_REMEDY = (
    "the reconciler merges the base branch in, re-derives "
    "what conflicts at landing, pushes, and lets a fresh "
    "CI round settle on the reconciled head"
)


LABEL_STALE = "entry-label-stale"


LABEL_STALE_TITLE = "entry label stale: the chain moved"


LABEL_STALE_REMEDY = (
    "the landing step corrects the label when the PR "
    "lands (doc changelog land); or the entry takes the "
    "versionless working name (next-<slug>.md) and "
    "claims nothing"
)


GENERATED_STALE = "generated-stale"


GENERATED_STALE_TITLE = "red, generated stale: main moved"


GENERATED_STALE_REMEDY = (
    "the reconciler merges the base branch in, regenerates "
    "the generated surfaces over the merged tree, re-derives "
    "the baselines at landing, reads the composed tree with "
    "the verify read, pushes, and lets a fresh CI round "
    "settle on the reconciled head"
)


# The generated-surfaces check's run name, as the setup
# ci generator writes the job (issue #1307): the one
# verify-only read over every declared surface. The
# generated-staleness condition reads the failing set
# for exactly this name.
GENERATED_CHECK_NAME = "generated"


WAITING_CONFLICTED = "waiting-conflicted"


WAITING_CONFLICTED_TITLE = "waiting, conflicted: main moved"


WAITING_CONFLICTED_REMEDY = (
    "the reconciler merges the base branch in, regenerates "
    "the generated surfaces over the merged tree, re-derives "
    "the baselines at landing, reads the composed tree with "
    "the verify read, pushes, and lets a fresh CI round "
    "settle on the reconciled head"
)


STALE_COURSE = "stale-course"


STALE_COURSE_TITLE = "red, staleness alone: main moved"


STALE_COURSE_REMEDY = (
    "the reconciler merges the base branch in, regenerates "
    "the generated surfaces over the merged tree, re-derives "
    "the baselines at landing, re-proves the failing checks' "
    "local forms over the composed tree, pushes, and lets a "
    "fresh CI round settle on the reconciled head"
)


# The flag — reserved for valid issues (the Author's
# amendment, 2026-12-14): the routine main-moved case is
# reconciled by the system and never flagged; a flag
# names the issue the reconciliation met, not the state
# it met it in. Classes:
FLAG_TRANSITION = "watch-flag"


FLAG_CONTENT_CONFLICT = "content-conflict"


FLAG_RED_ON_RECONCILED = "red-on-reconciled"


FLAG_BASELINE_BEYOND_GROWTH = "baseline-beyond-growth"


FLAG_REPEATED_FAILURE = "repeated-reconciliation-failure"


FLAG_GENERATED_STILL_STALE = "generated-still-stale"


FLAG_COURSE_DEFECT = "course-defect"


# What clears a beyond-growth flag, standing on the
# flag record itself (issue #701): the check's expected
# remedy, named where the refusal fires — the raise is
# the exception, not the way forward.
BEYOND_GROWTH_REMEDY = (
    "the page trimmed or split so the merged tree "
    "measures within the union of the claims; or a "
    "raise recorded under the standing override "
    "(--allow-raise with its reason and --raise-issue), "
    "the named exception"
)


# A PR whose reconciliation has failed this many times
# stops being retried: the next trigger flags the
# repetition itself.
MAX_RECONCILE_FAILURES = 2


# GitHub's mergeable_state words that carry no conflict:
# the PR merges (unstable/behind/blocked are mergeable
# states whose obstacle is not a conflict; draft is the
# author's own hold). Only "dirty" names a conflict.
_CLEAN_STATES = ("clean", "unstable", "behind", "blocked", "has_hooks", "draft")
