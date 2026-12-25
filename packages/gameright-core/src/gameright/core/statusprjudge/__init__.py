"""The pr-verify derivation's facts (issue #729):
the handed reads lifted into the fields the verdict
judges, and the dispatch between the merge verdict
and the landing verdict (the verdict builders stand
in ``statusprverdict``). Pure over the reads' values:
a payload that is not the canonical read's shape is
a plain-words problem, never a fabricated fact.

The lift from the raw check-runs payload is an
explicit projection (issue #898): every run in the
payload is accounted for — judged, set aside in a
named contest, superseded by its cluster's standing
run, or named as a loss with the reason it could not
be attributed (a misshapen record, a head that is
not the PR's head, a run the cluster rule cannot
place). A loss is a finding on the verdict, never a
silent drop: the verdict computed over losses says
so on its face and does not certify.
"""
from __future__ import annotations
from .facts import (
    check_facts,  # noqa: F401
    judge,  # noqa: F401
    pr_facts,  # noqa: F401
)
