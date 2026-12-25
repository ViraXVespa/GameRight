"""The pr-verify verdicts (issue #729): the merge
verdict and the landing verdict, built from the
facts ``statusprjudge`` lifts from the handed reads.
Each verdict states its halves separately before
their conjunction, names every reason it rests on,
and passes only on the state its name claims — no
vacuous pass over an unread or unsettled half.
Both verdicts carry the body-scan section (issue
#787, ``statusprscan``): it flags, never moves state.
The merge verdict also carries the projection's
losses (issue #898): runs in the raw payload the
projection could not attribute, named with their
reasons — and a verdict computed over losses does
not certify, so the read never reads cleaner than
its evidence.
"""
from __future__ import annotations
from .landing import landing_verdict  # noqa: F401
from .merge import (
    _MERGEABLE_STATES,  # noqa: F401
    merge_verdict,  # noqa: F401
)
