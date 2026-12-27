"""The changelog landing step: assignment at landing (issue #655).

The sequential label is an auto-increment the machinery gives at
landing (the Author's ruling, 2026-12-14), not a claim an authoring
desk makes. An entry in flight carries its bump and prose under
``next-<slug>.md``; this step, on the branch's clean checkout
against the live base ref, assigns the chain's next number from
the chain standing then. A claimed label the chain has taken is
renamed here, prose and bump byte-identical, before the merge.
The module writes only entry filenames, as one commit, and re-runs
the change check's naming verdict before it writes. A pooled repo
has nothing to assign, and landing there is refused. The
version-labelled shape (issue #761) is the same act over a
provisional label. The weekly shape (issue #1994) is the same
act over the calendar: the label is the landing date's week
under the repo's declared epoch, and the count one past the
week's standing counts in the live chain — so a landing ahead
of this one in the same week stands read, and the count it
took is never taken twice.

The weekly shape's home moved (GR #2027, the Author's settled
form): a branch-side weekly assignment reads a base that can
move between the assignment and the merge, and the count it
took can be taken again by a landing that slips in between —
the coupling whose doubled counts the diff check policed
(issue #2067) and the targeted renumber cured (issue #2069).
The weekly assignment therefore stands at the merge, in
``land_merged``: the step runs on the merged tree, reads the
merged chain from the tree itself, and assigns the standing
working entries their counts in landing order, as one
mechanical commit — no landing can slip between the
assignment and the merge, because the merge has already
happened. The branch step refuses under the weekly derivation,
naming the merge act. ``land_merged`` serves the other
derivations the planner serves, for a pool that reached the
merged tree unnumbered; the branch step remains their form.
A same-label slug rename is not this step's
act: the change check certifies it (``labelled_slug_renames``,
issue #1294) — the removed and added names are the one entry,
and a label that is dropped or changed is still a deletion.

Names already claimed are corrected here, not by a person after a
red merged head: the rename touches the filename only, because an
unreleased entry's name carries no content of its own. Placement
stays the changelog family's: derivation lives in changelogpool and
changelog, and this module is the consumer that writes at merge.
The step refuses a plan the naming verdict would refuse, and it
refuses a checkout that is not the clean branch it contracts for.
A naming refusal stops the commit: the post-assignment tree is
re-judged first, and the step writes nothing the check refuses.
The check's own words name that refusal.
"""
from __future__ import annotations
from .land import (
    LandingOutcome,  # noqa: F401
    labelled_slug_renames,  # noqa: F401
    land,  # noqa: F401
)
from .merged import land_merged  # noqa: F401
from .plan import (
    LandingPlan,  # noqa: F401
    LandingStep,  # noqa: F401
    _added_entry_names,  # noqa: F401
    plan_landing,  # noqa: F401
)
