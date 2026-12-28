"""The split test files' allocation, at the merge (GR #2424).

A numbered test family's next number used to be an allocation
a landing made in-branch against a moving base: two landings
in one family in the same hours both took the family's next
number, and the merge paid a renumber by hand (GR #2207's
census, entry 21 — GR #2179's and GR #2180's builds both
created the same family's next numbered file).

The form is the changelog's own, in the merge act's shape
(``changelogland``): a part that would take a family number
rides in the PR under a working name unique by construction —
``test_<family>_next_<slug>.py`` — and the merge act, run on
the merged tree, assigns every standing working file its
family's next number in landing order, as one mechanical
commit. The assignment carries its re-keys: the references
that name the old stem in the suite directory, the suite's
shard-weights table, and ``design/platform_cases.yaml`` move
with the rename in the same commit, each substitution counted
in the plan and verified as applied. References standing as
history (``design/prove_rules.yaml``'s diff-drift pairs) are
classified, never re-keyed; anything else the act cannot
classify is a refusal, named.
"""
from __future__ import annotations

from .action import tests
from .merged import LandingOutcome, TestsLandError, land_merged
from .plan import Plan, Step, plan_assignments

__all__ = [
    "LandingOutcome",
    "Plan",
    "Step",
    "TestsLandError",
    "land_merged",
    "plan_assignments",
    "tests",
]
