from __future__ import annotations

"""The condition route consumer (GR #2893): the
route from the database to the thing that needs to
act on it.

The noticing derivations stood whole and the route
out of them stood nowhere. The conditions family
pictures a course's death (``died-unexpectedly``,
pictured), a course's silence past the standing
hour (``open-course-silence``, fired to the wake
fabric), and a pull request's red standing unread
past the standing hour (``pr-red-standing``, fired
likewise) — and the wake fabric's rows are a record
whose consumer the read surface derives, not a
charge any desk receives: the five-hour stall of
2026-12-30 stood in the derivations the whole time
(PR #2888's red among them) and no actor was
reached. The Author's correction states the route's
form: from the db to the thing that needs to act on
it — the owning desk, through the chain's own
trigger form — not to main, and not through main.

This consumer is that route, in the standing
consumer form (the revival consumer's shape): it
stands on the domain channel — the notices are only
the trigger — and each cycle re-reads
``standing_conditions`` for the routed kind set,
stated once below as its declaration, and for each
standing instance derives the actor that owns the
work and writes it a delivery in the outbox (the
deliveries table — the chain's standing charge to a
desk, carried to the desk's inbox of record by the
router runner's relay). The derivation is the
layer's own, per kind:

- the worker kinds: the worker's desk from
  ``standing_workers`` (GR #2825's cured derivation,
  the row's ``desk_name``). A row carrying no desk
  is the worker-desk-unresolved species: no delivery
  is written and the instance stands counted in the
  cycle's result with its ground — its naming
  already stands in the conditions, and an empty
  recipient is a defect in the pass, not a delivery
  (GR #1598's discipline, carried whole).
- the pull-request kind: the desk that owns the
  pull request's repository, from
  ``standing_relations`` — the BoardRouter's
  owning-desk read, in its form.

The delivery stands in the outbox's dedupe form:
kind ``condition.routed``, its summary the
condition's own ground, its ask the act the charge
carries (stated per kind below), and its refs
carrying the condition, its table, row, key and
since, keyed by a ``source_key`` composed from the
instance's identity — ``condition:<kind>:<table>:
<row_id>:<since>``. The dedupe is judged against
every delivery standing under that key, delivered
or not: one condition instance earns exactly one
charge however many wakes re-read it, and an
instance that clears and re-stands carries a new
since and earns a new charge. A charge standing
untaken pictures in its turn as delivery-unactuated
(GR #2448) — the family's standing backstop, which
this route composes with rather than around.

Bounds: the route sets none. It reads the
conditions as they derive — a death at its
standing, a silence at the standing hour (GR
#2778's sibling form), a red at GR #2535 leg C's
standing hour. GR #2778's worker-silent joins the
routed set by the set's own declaration when its
branch lands; ``pr-green-unlanded``, leg C's other
half standing in the same dead end, is the set's
standing candidate, named on GR #2893's face and
not silently included here.

The boot recovery's courses half reads this same
derivation in its one-shot form (the deployment
runner's ``--once``): the recovery's act charges
each dead course's desk through this route in the
act itself, deduped against the standing consumer's
charges by the same source_key — one derivation,
two carriers, no second form.

Placement is the deployment's: this consumer runs
as a runner beside the standing signal units, on
its channel alone. It polls nothing: a layer with
no routed condition standing costs it one re-read
per wake, answered from the rows standing.
"""
import json
from .notices import DOMAIN, WakeReread
from .results import ConditionRouteResult


#: The routed kind set, stated once: each kind and
#: the ask its charge carries — the act the owning
#: desk is charged to take, in plain words, standing
#: on the delivery where delivery-unactuated reads
#: it. A kind joins this set by its own course's
#: declaration, as GR #2778's worker-silent will;
#: the set names no kind its branch does not stand.
ROUTED_KINDS = {
    "died-unexpectedly": (
        "the seat died mid-course: revive it in place"
        " or dispatch its successor, and state which"
        " on its card"),
    "open-course-silence": (
        "the seat stands silent past the hour with its"
        " course open: read its standing and revive,"
        " succeed, or hold it, stated on its card"),
    "pr-red-standing": (
        "the pull request stands red past the standing"
        " hour: read the red and cure it in the pull"
        " request, or state its ground on it"),
}


class ConditionRouteConsumer(WakeReread):
    """The conditions' route out: a wake on the
    domain channel, a re-read of the standing routed
    conditions, and one delivery derived per instance
    to the desk that owns the work."""

    CHANNELS = (DOMAIN,)

    CONNECTION_NAME = "consumer-conditionroute"

    def _owning_desk(self, repository_id):
        """The desk that owns a repository, from the
        assignments table's relations — the
        BoardRouter's owning-desk read in its form:
        the entry naming the repository first, an
        unbound entry next; None where no relation
        names the repo or stands unbound."""
        row = self._row(
            """
            SELECT root_name FROM standing_relations
            WHERE repository_id = %s OR repository_id IS NULL
            ORDER BY (repository_id IS NULL), id LIMIT 1
            """,
            (repository_id,),
        )
        return row["root_name"] if row else None

    def _desk_for(self, instance):
        """The actor that owns one condition instance's
        work: (desk, join) — the join naming the
        derivation that yielded it — or (None, join)
        where the layer assigns the work to no desk."""
        if instance["table"] == "workers":
            worker = self._row(
                "SELECT desk_name FROM standing_workers"
                " WHERE id = %s",
                (int(instance["row_id"]),),
            )
            if worker is None:
                return None, "standing-workers-desk"
            return worker["desk_name"], "standing-workers-desk"
        if instance["table"] == "pull_requests":
            pr = self._row(
                "SELECT repository_id FROM"
                " standing_pull_requests WHERE id = %s",
                (int(instance["row_id"]),),
            )
            if pr is None:
                return None, "standing-relations"
            return (self._owning_desk(pr["repository_id"]),
                    "standing-relations")
        return None, "unrouted-table"

    def _route(self, result, instance):
        kind = instance["condition"]
        since = instance["since"]
        since_iso = (since.isoformat()
                     if since is not None else "")
        source_key = (
            f"condition:{kind}:{instance['table']}:"
            f"{int(instance['row_id'])}:{since_iso}")
        desk, join = self._desk_for(instance)
        if desk is None or not str(desk).strip():
            # No desk owns the work the layer can name:
            # no row is written, and the instance stands
            # in the cycle's record with its ground —
            # its naming in the conditions is the
            # layer's record of the defect.
            result.unrouted.append(
                (kind, instance["key"],
                 instance["ground"]))
            return
        standing = self._row(
            "SELECT id FROM deliveries"
            " WHERE refs->>'source_key' = %s",
            (source_key,),
        )
        if standing is not None:
            result.deduped += 1
            return
        refs = {"condition": kind,
                "table": instance["table"],
                "row_id": int(instance["row_id"]),
                "key": instance["key"],
                "since": since_iso,
                "join": join,
                "source_key": source_key}
        row = self._row(
            "INSERT INTO deliveries"
            " (desk, kind, summary, ask, refs)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (desk, "condition.routed",
             str(instance["ground"] or ""),
             ROUTED_KINDS[kind],
             json.dumps(refs, sort_keys=True)),
        )
        result.routed.append(
            (kind, instance["key"], desk, int(row["id"])))

    def _route_instance(self, result, instance):
        """One instance's route, in its own transaction:
        its desk derivation reads, its dedupe read and
        the delivery write it guards together — the
        atomic unit this consumer's own dedupe design
        names (one condition instance earns exactly one
        charge however many wakes re-read it). The
        dedupe read narrows to the item by construction:
        it is keyed by the one instance's source_key, so
        it stands in the item's own form inside the
        item's transaction (GR #2927)."""
        self._transact(lambda: self._route(result, instance))

    def _act(self, notices, dead):
        # The grain is the instance (GR #2867, applied
        # to the seventh consumer by GR #2927): the
        # standing instances are enumerated under a read
        # that commits first, and each instance's route
        # runs in that instance's own transaction — the
        # form this replaces held the enumeration, every
        # derivation read, every dedupe read and every
        # delivery write in one transaction spanning the
        # pass, so a resting cycle's share locks and
        # transaction stood against the layer's adoption
        # for the pass's whole span. No semantics named
        # the pass-wide snapshot: an instance that clears
        # between the enumeration and its route is routed
        # once against standing state, its charge deduped
        # by key on any later pass, and an instance the
        # enumeration missed is the next wake's re-read,
        # this consumer's standing form. The cycle's
        # result is cycle memory carried in the result
        # object, not transactional state.
        result = ConditionRouteResult(dead_letters=list(dead))
        marks = ", ".join(["%s"] * len(ROUTED_KINDS))
        instances = self._rows(
            "SELECT condition, \"table\", row_id, key,"
            " ground, since FROM standing_conditions"
            f" WHERE condition IN ({marks})"
            " ORDER BY condition, row_id",
            tuple(ROUTED_KINDS))
        self.db.commit()
        for instance in instances:
            self._route_instance(result, instance)
        return result
