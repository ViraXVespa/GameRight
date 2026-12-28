from __future__ import annotations

"""**The sweep consumer** (GR #1579, slice 3): the
verification sweeps' standing crank. A wake on the
domain channel — a landing's entry into
verification, a regression result's recording, any
of the layer's writes — runs the pools that stand
due at the asking, each pool's interval read from
the sweep configuration's declaration in the
triggers table, never from a constant and never
from a timer of the consumer's own: no timed poll
stands in this chain. The crank's act is the write
side's (`domainwrite.verification_crank`): the due
pool's members grouped by their derived door, each
judged by its door's newest regression record
since its entry, the outcomes recorded through
slice 1's outcome act with the sweep named as
recorder, one sweep row closing the crank.

A wake with no pool due is a cycle over nothing:
the crank writes nothing and the cycle records
nothing — the consumer's silence is the standing
form, as every consumer in this layer stands. The
assignment the outcomes call for — the platform
close on a pass, the reassignment on a failure —
is slice 4's act, not this consumer's: the sweep
records outcomes in the layer and nothing more.
"""
from .notices import DOMAIN, WakeReread
from .results import SweepResult


class SweepConsumer(WakeReread):
    """The sweeps' crank in the domain layer: woken
    by the layer's own writes, running the pools
    their declared intervals make due."""

    CHANNELS = (DOMAIN,)

    CONNECTION_NAME = "consumer-verification-sweep"

    def _act(self, notices, dead):
        from ..domainwrite import verification_crank

        result = SweepResult(dead_letters=list(dead))

        def cycle():
            rows = verification_crank.crank_due(self.db)
            result.pools = [row[1] for row in rows]
            result.passed = sum(int(row[5]) for row in rows)
            result.failed = sum(int(row[6]) for row in rows)
            return result

        return self._transact(cycle)
