from __future__ import annotations

"""**The assignment consumer** (GR #1579, slice 4):
the verification assignment's standing crank. A
wake on the domain channel — an outcome's
recording is a domain write, as is every landing
and sweep the outcomes follow — runs the crank
over the candidates standing unassigned at the
asking: each issue whose newest entry carries an
outcome no assignment row stands for takes the
platform act its outcome determines (a full pass
closes it with the result on its face, a partial
pass leaves the result on its face and the issue
standing on its remainder, a failure posts the
result and reopens it where the platform stands
it closed). The crank's act is the write side's
(`domainwrite.verification_assignment`): the
platform judged fresh from the platform in each
act, the assignment record written per act as it
lands, a refusal writing nothing and standing
named in the cycle's result for the next wake to
retry.

A wake with no candidate standing is a cycle over
nothing: the crank writes nothing and the cycle
records nothing — the consumer's silence is the
standing form, as every consumer in this layer
stands. No timed poll stands in this chain: the
wake is the layer's own writes, and a candidate
the wake's burst left standing is re-read whole
at the next wake, as the form stands.
"""
from ..domainwrite import verification_assignment
from .notices import DOMAIN, WakeReread
from .results import AssignmentResult


class AssignmentConsumer(WakeReread):
    """The assignment's crank in the domain layer:
    woken by the layer's own writes, assigning the
    outcomes standing unassigned at the asking."""

    CHANNELS = (DOMAIN,)

    CONNECTION_NAME = "consumer-verification-assignment"

    def __init__(self, listener_db, db, *, run=None):
        super().__init__(listener_db, db)
        self._run = run

    def _act(self, notices, dead):
        result = AssignmentResult(dead_letters=list(dead))
        assigned, refused = (
            verification_assignment.assign_standing(
                self.db, run=self._run))
        result.assigned = assigned
        result.refused = refused
        return result
