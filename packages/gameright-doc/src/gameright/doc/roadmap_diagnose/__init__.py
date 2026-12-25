"""The roadmap regeneration diagnosis, composed (issue #726,
re-grounded by #733).

`gameright doc roadmap diagnose` performs the reading the
retired read-roadmap-staleness skill carried as prose: the
check under both judges (the board-reading one and the
board-blind one, CI's), each rendered surface's freshness
named on its judge's own basis with the cause that separates
the two reads, the stored-vs-derived divergence with its
sync remedy, and the landing regeneration named as the
freshness remedy no change owes. The shape audit stated
the skill mechanical, so the reading stands here as
machinery. This module composes the report from the check's
own outputs — its problem lines, lifted verbatim, and the
freshness reads `_freshness` computed under each judge; a
cause is never invented here — it arrives with the freshness
read, keyed to the comparisons the check itself made.

Since #757 the report carries a second disagreement class
beside the divergence: the stated states — items whose
stored status stands ahead of the board's derivation on
their `ahead:` stated evidence. They are composed as their own
section, named distinctly from the board-moved divergence,
and they are never a verdict input: a stated state is
standing by design, and no remedy in this report moves it.
"""
from __future__ import annotations
from .compose import compose  # noqa: F401
from .judgement import (
    BOARD,  # noqa: F401
    SOURCE,  # noqa: F401
    fixable,  # noqa: F401
    problems_of,  # noqa: F401
)
