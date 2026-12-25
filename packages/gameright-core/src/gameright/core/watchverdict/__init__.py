"""The PR watcher's verdict core (issue #616): pure logic
over payloads — no I/O, no clock of its own, no network.

The watcher exists so the verify-and-merge loop stops
polling CI state: GitHub's webhooks are the trigger, and
this module is the brain every trigger path shares — the
webhook service (``watchserve``), the reconciler (``watch
reconcile``), and the fixture tests all judge through
these functions, so a verdict cannot differ by door.

Two constraints from the day's evidence bind the core:
check-runs are the only state read (the legacy combined
status is never consulted — on these repos it answers
"pending" forever), and a settled state or no event — a
run carrying a conclusion while its status is not
``completed`` (PR #2026's roadmap run sat exactly there
for ~20 minutes) is self-contradictory: not terminal,
never a fire. Terminal means every known run completed
and the suite counts agree.

The green set is ``{success, skipped, neutral}``: skipped
is a green PR's own shape (conditional jobs skip), so a
watcher that fired red on a skip would cry red on every
PR. Any other completed conclusion is red, and the event
names every failing run. State is one JSON-shaped dict,
threaded explicitly through every call, so tests can
replay a recorded delivery sequence.

Beside the verdict rides the mergeable condition (issue
#654): green earned against a stale base is green the
desk cannot merge — DepthDriver #2031 sat exactly there,
checks all passing while the PR stood conflicting, and
nothing in its check state said so. So every event
record carries a ``mergeable`` field — ``clean``,
``conflicting`` or ``unknown`` — read from the pull
request's own mergeable state, never folded into the
verdict: the verdict judges the checks alone, and a
settled-green PR standing conflicting fires its own
named transition, "green, unmergeable: main moved",
with the remedy on the event. The watcher surfaces; the
repair stays the owning desk's, under its own authority
— this module never merges, pushes, or resolves.

Beside the verdict also rides the label-staleness
condition (issue #669, #655 part 3): a waiting PR whose
claimed changelog label a landing ahead of it has taken
learns it as its own named transition, "entry label
stale: the chain moved", with the remedy on the event.
The fact is read from the live chain and the PR's entry
set through the changelog machinery's own derivation
(the read lives in ``watchact``, where the git hands
are); this core only records the fact and fires on it.
The condition exists for claimed names only: an entry
under the versionless working name claims no number,
so there is nothing for the chain to take — the
condition retires with the claimed form. Surface and
trigger only, here as everywhere in the watcher: the
correction is the landing step's and the reconcile
act's, never the watcher's.

Beside the verdict also rides the generated-staleness
condition (issue #1846): a settled-red PR whose only
failing check is the generated-surfaces job (``setup
verify``'s CI form) is very often not broken by its own
hand — a landing on the base moved a generated surface's
source, and the PR's merge tree pairs the new source
with the surface as its branch carries it. That state
has its own named transition, "red, generated stale:
main moved", and the reconciler's act is its remedy
too: the same merge-in and re-derivation, with the
registry surfaces regenerated over the merged tree and
the composed tree read by the verify read itself
before anything pushes. The condition is completed by
a fact the check runs cannot carry — that the base
actually moved under the head — so, like the
label-staleness condition, it is completed by a read:
the base fact (``note_base_fact``), the head's
merge-base with the base and the base's standing head,
read from the host's compare read and noted through
the reconcile path. A head the reconciler itself
produced is excluded: its red already flags as
red-on-reconciled, and the act never answers its own
product. Surface and trigger only, here as everywhere
in the watcher: the cure is the reconcile act's, never
the watcher's.

Beside the verdict also rides the waiting-conflicted
condition (issue #1576): a PR still waiting on its
checks — no verdict stands fired for its head — whose
mergeable fact reads conflicting. Neither settled
condition can speak for it: the green-unmergeable pair
needs the green, and the settled events wake the holder
only when the checks settle, which a conflict can hold
off indefinitely (the specimen stood with its required
checks pending behind the conflict, and the state was
first learned from the Author's screenshot). Like the
label-staleness condition, a mergeable read completes
this one on its own — no verdict is required and none
is implied — and once a verdict does fire for the head,
the verdict family owns it. The transition is the
reconciler's trigger in its waiting form: the
mechanical classes are corrected in place by the same
hands, and a conflict that is not mechanical flags to
the holder through the act, so the holder is woken with
the conflict named either way.

Beside the verdict also rides the stale-course
condition (issue #1929): a settled-red PR whose failing
checks speciate — each from its own lines, never its
name alone — as the generated/baseline staleness class
alone: the baselines judge's refusals and forked record
chains, generated surfaces standing behind their
sources, the catalogs class of stale derived content,
the size checks' moved ratchets. That red is wider
than the generated-stale condition's one named check
(the specimen's red spanned four checks carrying two
grounds), and no fact the check runs carry speciates
it, so, like the label-staleness condition, it is
completed by a read: the speciation read
(``note_stale_course``), the course command's own
reading of every failing check's lines against the
staleness tells, noted through the course's door. A
head the reconciler itself produced is excluded: its
red already flags as red-on-reconciled, and the act
never answers its own product. The transition is the
reconciler's trigger in its course form (``watch
reconcile-course``): the act serves it with the
registry regeneration on every act, the verify read
over the composed tree, and the course's re-proof of
the failing checks' local forms before anything
pushes — a speciation the re-proof overturns (a real
defect standing under the staleness) stops the course
with nothing pushed. Surface and trigger only, here
as everywhere in the watcher: the cure is the
reconcile act's, never the watcher's.
"""
from __future__ import annotations
from .constants import (
    BEYOND_GROWTH_REMEDY,  # noqa: F401
    EVENT_KIND,  # noqa: F401
    EVENT_VERSION,  # noqa: F401
    FLAG_BASELINE_BEYOND_GROWTH,  # noqa: F401
    FLAG_CONTENT_CONFLICT,  # noqa: F401
    FLAG_COURSE_DEFECT,  # noqa: F401
    FLAG_GENERATED_STILL_STALE,  # noqa: F401
    FLAG_RED_ON_RECONCILED,  # noqa: F401
    FLAG_REPEATED_FAILURE,  # noqa: F401
    FLAG_TRANSITION,  # noqa: F401
    GENERATED_CHECK_NAME,  # noqa: F401
    GENERATED_STALE,  # noqa: F401
    GENERATED_STALE_REMEDY,  # noqa: F401
    GENERATED_STALE_TITLE,  # noqa: F401
    GREEN_CONCLUSIONS,  # noqa: F401
    LABEL_STALE,  # noqa: F401
    LABEL_STALE_REMEDY,  # noqa: F401
    LABEL_STALE_TITLE,  # noqa: F401
    MAX_RECONCILE_FAILURES,  # noqa: F401
    STALE_COURSE,  # noqa: F401
    STALE_COURSE_REMEDY,  # noqa: F401
    STALE_COURSE_TITLE,  # noqa: F401
    UNMERGEABLE,  # noqa: F401
    UNMERGEABLE_REMEDY,  # noqa: F401
    UNMERGEABLE_TITLE,  # noqa: F401
    WAITING_CONFLICTED,  # noqa: F401
    WAITING_CONFLICTED_REMEDY,  # noqa: F401
    WAITING_CONFLICTED_TITLE,  # noqa: F401
)
from .evaluate import (
    apply_check_runs,  # noqa: F401
    apply_event,  # noqa: F401
)
from .facts import (
    base_fact_for,  # noqa: F401
    label_stale_for,  # noqa: F401
    note_base_fact,  # noqa: F401
    note_label_stale,  # noqa: F401
    note_reconcile_failure,  # noqa: F401
    note_reconciled,  # noqa: F401
    note_stale_course,  # noqa: F401
    reconcile_failure_count,  # noqa: F401
    reconciled_shas,  # noqa: F401
    stale_course_for,  # noqa: F401
)
from .flags import flag_event  # noqa: F401
from .mergeable import (
    _iso,  # noqa: F401
    find_registration,  # noqa: F401
    mergeable_for,  # noqa: F401
    mergeable_from_pr,  # noqa: F401
    new_state,  # noqa: F401
    note_mergeable,  # noqa: F401
    register,  # noqa: F401
    unregister,  # noqa: F401
    verdict_for_runs,  # noqa: F401
    verify_signature,  # noqa: F401
)
from .transitions import (
    _label_stale_transition,  # noqa: F401
    _unmergeable_transition,  # noqa: F401
)
from .waiting import _stale_course_transition  # noqa: F401
