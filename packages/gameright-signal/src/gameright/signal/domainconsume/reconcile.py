from __future__ import annotations

"""- **The reconciler — re-homed as
  :class:`DomainReconciler`.** What reconciliation
  remains when relations and state arrive as signals is
  the divergences no signal announces: the cross-row
  standings the schema's own constraints cannot state.
  The successor's set is closed and named — a claim
  held by a worker who stands finished (the write
  side's finish clears its claims in its own act since
  GR #1823; this branch stands as the guard for a
  finish that never lands on that path at all), a Job
  standing open under a finished worker, a worktree
  entry standing taken whose Job stands finished, a
  resource entry standing started under a finished
  worker. A wake on the
  domain channel runs one pass over the four classes'
  standing state; each correction is a state write in
  its leg's own transaction, its notice fired inside
  it (the internal writer's form — the pass is one of
  the design's contained internal writers), and the
  pass's result names every correction with its
  ground. Each correction also persists as standing
  state in the same transaction (GR #1822's noticing:
  ``reconciler_corrections``, carried by the read
  layer beside the conditions the branches picture),
  so the reconciler's activity stands readable on the
  record rather than living only in a pass's result. A pass finding nothing writes nothing and
  fires nothing. Its per-issue polling half — the
  whole-pool replay against GitHub that learned what
  the relation events now deliver as signals — dies
  with the subscription gap's cure: this module holds
  no GitHub reader at all, and no consumer in this
  layer polls a relation or a state the ingress
  delivers as a signal.
"""
from ..domainread.conditions_sql import (
    _ESCALATING_LEADS, _FIRED_KINDS)
from ..domainwrite import DOMAIN_CHANNEL, domain_payload
from .notices import DOMAIN, WakeReread
from .results import ReconcileResult
from .reconcile_checks import ReconcileChecks
from .conditions import ConditionFiring


class DomainReconciler(WakeReread, ReconcileChecks, ConditionFiring):
    """The reconciler's successor: the divergences no
    signal announces, corrected as state writes at the
    wake.

    The pass's set is closed — four cross-row standings
    the schema's constraints cannot state. Each stands
    as a query over the domain tables and a correction
    in its leg's own transaction, its domain notice
    fired inside the transaction, delivered at commit:
    the pass is an internal writer in the design's
    contained sense, and its corrections announce
    themselves exactly as the ingress's writes do.

    The standing-conditions slice (GR #1945–#1948,
    GR #1951) extends the pass in its own form, in two
    acts. The fifth correction closes a seat's row
    from its observed end: a worker the surface member
    reads finished while its row stands open is closed
    by the pass itself — standing, Job, and claims in
    the leg's transaction, the end's species as the
    correction's ground — so no desk hand and no seat
    act stands in the finish path. And the pass fires
    the standing conditions the read layer derives
    (heavy-job-overrun, census-disagreement,
    quiet-seat-residue, stale-course) to main through
    the wake fabric: one wake row per standing
    instance, keyed by the condition, its subject, and
    the moment the ground dates from, so a condition
    that stands across many passes fires once and a
    condition that clears and stands again fires
    again. The stale-course firing (GR #1976) is the
    set's first PR-side member: the wake names the
    pull request, and the standing course consumer —
    a deployment runner holding a checkout — is its
    act; the pass itself holds no tree and cranks
    nothing. The census
    condition's count form is evaluated here rather
    than in the view, which stands before the prepared
    panels it would count. Silence is the default: a
    pass over a house in agreement fires nothing."""

    CHANNELS = (DOMAIN,)

    CONNECTION_NAME = "consumer-reconciler"

    def _note(self, table, row_id, key):
        self.db.execute(
            "SELECT pg_notify(%s, %s)",
            (DOMAIN, domain_payload(table, row_id, key)))

    def _record(self, result, correction):
        """One correction, recorded as it is made: the
        pass's result names it, and the standing record
        (``reconciler_corrections``) carries it — written
        here, inside the correction's leg transaction,
        so a correction that stands unrecorded cannot
        happen
        (GR #1822's noticing: the corrections persist as
        standing state beside the conditions they
        answer)."""
        self.db.execute(
            "INSERT INTO reconciler_corrections"
            " (kind, table_name, row_id, ground)"
            " VALUES (%s, %s, %s, %s)",
            (correction.kind, correction.table,
             correction.row_id, correction.ground),
        )
        result.corrections.append(correction)


    #: The conditions the pass fires (GR #1945–#1947;
    #: stale-course joins them by GR #1976): the read
    #: layer derives them; the pass carries each
    #: standing instance to main through the wake
    #: fabric, once. The set composes at load from
    #: the conditions' own declarations — each
    #: branch module states its kind's posture once,
    #: beside its branch (GR #2207's ledger, entry
    #: 11; built by GR #2356) — and stands here as
    #: the composed tuple the firing pass reads:
    #: GR #2046's one statement, its home moved to
    #: the declarations, never restated. Two of its
    #: members' grounds, carried from the hand-kept
    #: tuple this replaces: deployment-cycle-failing
    #: (GR #2345) — the cycle that completes and
    #: fails in place refreshes the completion the
    #: stale species ages, so its run is invisible
    #: to that watcher; the failing species pictures
    #: it past its bound, its consumer main on the
    #: stale species' reasoning — and
    #: consumer-connection-bound (GR #1692) — a
    #: connection pile cannot cure itself, so its
    #: consumer is main, by wake, once per standing
    #: instance. GR #1948's generated-class
    #: condition stands retired by GR #1929's landing
    #: and is not among them.
    _FIRING_CONDITIONS = _FIRED_KINDS


    #: The stop species whose unconsumed standing
    #: escalates to the Author (GR #2254): the firing set's
    #: seat stops — the held seat (GR #2245), the
    #: silent seat (GR #2182), the board stop
    #: (GR #2201, whose bespoke tier this set's
    #: derivation generalizes). The set composes
    #: from the same declarations as the firing set
    #: (GR #2356): a kind stands in it by declaring
    #: its lead-in on its branch. Each
    #: kind's value is its own naming lead-in — the
    #: span its condition already waits inside its
    #: since before it will picture (the
    #: course-silence hour; zero where the since is
    #: the stop itself) — and the pass escalates an
    #: instance standing the standing hour past that
    #: lead-in, on the condition's standing, never on
    #: a wake's paperwork: the bound derives from
    #: each species' own record, as GR #2254's card
    #: charges. The set's exclusions stand on the
    #: card's Understand: quiet-seat-residue's since
    #: already stands past the backstop at its first
    #: picture, stale-course is a course standing
    #: rather than a seat stop, and the remaining
    #: kinds are not seat stops at all.
    _ESCALATING_CONDITIONS = _ESCALATING_LEADS


    def _act(self, notices, dead):
        # The grain is the leg (GR #2867): each leg
        # runs in its own transaction, in the pass's
        # standing order — a leg's corrections and
        # their notices stand or fall together exactly
        # as they did inside the pass's span, and a
        # cycle resting between legs holds no lock at
        # all. The pass-long form held every leg's
        # reads and writes in one transaction for the
        # pass's whole span, against the adoption's
        # bound.
        result = ReconcileResult(dead_letters=list(dead))
        for leg in (self._close_unclosed_ends,
                    self._stale_claims,
                    self._orphaned_jobs,
                    self._stranded_worktrees,
                    self._stranded_resources,
                    self._fire_conditions):
            self._transact(lambda leg=leg: leg(result))
        return result
