"""The GitHub adapter's webhook intake (plan §3.1): one
delivery mapped to envelope events, with the same source
identities the polling deriver produces, so a movement both
paths see is one event to the router. The subscribed set
includes ``issue_comment`` and pull-request review comments,
not only state changes.

A ``check_run`` delivery derives the settlement's
events (GR #1479, GR #1538, GR #1698): the settlement's
record, the settled red, and the settled green's
addressed wake. One run's conclusion is not a
settlement, so the delivery itself is judged
against the head's whole check set, read live through
the caller's ``checks_reader`` — every suite for the
head completed with its run count met, and the watcher's
verdict core (``gameright.core.watchverdict``, the brain
every trigger path shares, so a verdict cannot differ by
door) settled on the runs. Every settlement the
derivation judges writes its record first: ``ci.settled``,
once per PR standing on the head, holder-free, carrying
the settlement's whole run set in its source record —
the fact the serve's pr-verdict composition reads
(GR #1698), keyed per (repo, PR, head, verdict word) so
a re-run flip lands as its own movement under the
journal's content-free dedupe identity, where a
same-verdict re-settlement collapses to the first
recorded settlement, ci.red's standing discipline.
Settled red then emits ``ci.red``
under the poll path's own source key, so the two paths'
settled reds are one event to the router; red-so-far
emits nothing. A settled green emits ``ci.wake`` — once
per PR standing on the head, addressed in its refs to
the seat the claims record names as holding an issue
the PR references, resolved live through the caller's
``holder_reader``. The green's deliberation on #1479's
face was about noise — a green *broadcast* is a firing
nobody routes on — so the wake is holder-gated at the
source: a settled green no seat holds wakes no one, and
without a holder reader a check-run delivery derives no
wake, exactly as a bare intake derives no settlement:
no settlement is ever fabricated from the delivery
alone, and no wake is ever addressed from a guess. The
record is not a broadcast: it routes nowhere, and it
stands whether or not a wake stands beside it — the
holder gate governs the addressing, never the fact.

Split from githubadapter.py at the file cap: webhook intake,
poll differ, and live source are the module's three named
joints. The comment derivation both paths share stays in
githubadapter.py, where the poll path also consumes it.
"""
from __future__ import annotations
from .checks import (
    ChecksReader,  # noqa: F401
    HolderReader,  # noqa: F401
)
from .events import events_from_webhook  # noqa: F401
