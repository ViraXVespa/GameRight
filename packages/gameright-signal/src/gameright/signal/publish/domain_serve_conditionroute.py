from __future__ import annotations

import json
import threading

from ..domainconsume.results import ConditionRouteResult
from ..domainwrite import DOMAIN_CHANNEL
from .domain_serve_ear import dict_row, dict_rows, start_ear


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
    "state-divergence-standing": (
        "a State-derived standing stands unreconciled"
        " past the hour: read the divergence where the"
        " composed view states it and cure the standing"
        " — rewrite the area's account against the"
        " design record, or record the worker's"
        " required step (or restate its routing)"),
}


class DomainServeConditionRoute:
    """The condition route in the serve's estate
    (GR #3040, leg 7 — the condition route consumer's
    cycle, GR #2893, re-homed on the Author's ruling:
    the landed consumer class deleted, its cycle
    implemented beside the database).

    The route is the consumer's, whole: from the
    database to the thing that needs to act on it —
    the owning desk, through the chain's own trigger
    form — not to main, and not through main. It
    stands on the domain channel — the notices are
    only the trigger — and each cycle re-reads
    ``standing_conditions`` for the routed kind set,
    and for each standing instance derives the actor
    that owns the work and writes it a delivery in
    the outbox: the worker kinds take the worker's
    desk from ``standing_workers`` (GR #2825's cured
    derivation), the pull-request kind the desk that
    owns its repository from ``standing_relations``,
    and the State-derived standing's area instances
    the desk through the routes join — the area's
    code-map row, its system's door in the routes
    family, the door's stated owner (GR #3148); its
    worker instances take the worker's desk as the
    worker kinds do.
    A row carrying no desk writes nothing and stands
    counted in the cycle's result with its ground —
    an empty recipient is a defect in the pass, not a
    delivery (GR #1598's discipline, carried whole).

    The delivery stands in the outbox's dedupe form:
    kind ``condition.routed``, its refs keyed by a
    ``source_key`` composed from the instance's
    identity — ``condition:<kind>:<table>:<row_id>:
    <since>`` — judged against every delivery standing
    under that key: one condition instance earns
    exactly one charge however many wakes re-read it,
    and an instance that clears and re-stands carries
    a new since and earns a new charge.

    The grain is the instance (GR #2867, applied to
    this route by GR #2927): the standing instances
    are enumerated under a read that commits first,
    and each instance's route — its desk derivation
    reads, its dedupe read and the delivery write it
    guards — runs in that instance's own transaction,
    the named atomic unit this route's dedupe design
    names. In the estate the unit stands on the
    serve's write connection under the write lock:
    the lock is held per instance, never across the
    pass, so the longest transaction the resting
    cycle holds is one item's work, as the consumer's
    grain stood. The ear is the estate's
    (domain_serve_ear): its own connection, the
    stand-up re-read at its stand, no cadence under
    it."""

    def derive_condition_route_cycle(self) -> ConditionRouteResult:
        """One condition-route cycle: the standing
        routed instances enumerated, and one delivery
        derived per instance to the desk that owns
        its work. Returns the cycle's record — the
        charges written, the instances deduped, and
        the instances no desk owns."""
        result = ConditionRouteResult()
        marks = ", ".join(["%s"] * len(ROUTED_KINDS))
        with self._write_lock:
            instances = dict_rows(
                self._write_db,
                "SELECT condition, \"table\", row_id, key,"
                " ground, since FROM standing_conditions"
                f" WHERE condition IN ({marks})"
                " ORDER BY condition, row_id",
                tuple(ROUTED_KINDS))
            self._write_db.commit()
        for instance in instances:
            self._route_instance(result, instance)
        return result

    def _route_instance(self, result, instance):
        """One instance's route, in its own transaction
        on the write connection under the write lock:
        its desk derivation reads, its dedupe read and
        the delivery write it guards together — the
        atomic unit this route's own dedupe design
        names (one condition instance earns exactly one
        charge however many wakes re-read it). The
        dedupe read narrows to the item by construction:
        it is keyed by the one instance's source_key, so
        it stands in the item's own form inside the
        item's transaction (GR #2927). A failure closes
        the instance's transaction alone and raises:
        the instances already routed stand committed,
        the instances unattempted stand for the next
        cycle's re-read."""
        with self._write_lock:
            db = self._write_db
            try:
                self._route(result, instance)
                db.commit()
            except Exception:
                try:
                    db.rollback()
                except Exception:
                    pass  # a lost connection has nothing
                    # to roll back; the failure is the
                    # record
                raise

    def _route(self, result, instance):
        db = self._write_db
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
        standing = dict_row(
            db,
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
        row = dict_row(
            db,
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

    def _desk_for(self, instance):
        """The actor that owns one condition instance's
        work: (desk, join) — the join naming the
        derivation that yielded it — or (None, join)
        where the layer assigns the work to no desk."""
        db = self._write_db
        if instance["table"] == "workers":
            worker = dict_row(
                db,
                "SELECT desk_name FROM standing_workers"
                " WHERE id = %s",
                (int(instance["row_id"]),),
            )
            if worker is None:
                return None, "standing-workers-desk"
            return worker["desk_name"], "standing-workers-desk"
        if instance["table"] == "pull_requests":
            pr = dict_row(
                db,
                "SELECT repository_id FROM"
                " standing_pull_requests WHERE id = %s",
                (int(instance["row_id"]),),
            )
            if pr is None:
                return None, "standing-relations"
            return (self._owning_desk(pr["repository_id"]),
                    "standing-relations")
        if instance["table"] == "area_divergences":
            # The State-derived standing's area
            # instance (GR #3148): the desk through
            # the routes join — the area's code-map
            # row names its system, the routes family
            # names the system's door (its first door
            # in the family's stated order, the same
            # pick the branch's ground states), and
            # the door's stated owner is the desk the
            # charge goes to. No door standing for the
            # area's system, the instance stands
            # unrouted, counted with its ground.
            area = dict_row(
                db,
                "SELECT rd.owner AS desk"
                " FROM design.current_codemap_rows c"
                " JOIN design.routes_door_systems ds"
                "   ON ds.system = split_part(c.system,"
                "      ' — ', 1)"
                " JOIN design.routes_doors rd"
                "   ON rd.door = ds.door"
                " WHERE c.slug = %s"
                " ORDER BY ds.ordinal, ds.door LIMIT 1",
                (str(instance["key"]),),
            )
            if area is None:
                return None, "routes-join"
            return area["desk"], "routes-join"
        return None, "unrouted-table"

    def _owning_desk(self, repository_id):
        """The desk that owns a repository, from the
        assignments table's relations — the BoardRouter's
        owning-desk read in its form: the entry naming
        the repository first, an unbound entry next; None
        where no relation names the repo or stands
        unbound."""
        row = dict_row(
            self._write_db,
            """
            SELECT root_name FROM standing_relations
            WHERE repository_id = %s OR repository_id IS NULL
            ORDER BY (repository_id IS NULL), id LIMIT 1
            """,
            (repository_id,),
        )
        return row["root_name"] if row else None

    def start_condition_route_cycle(self, stop: threading.Event) -> None:
        """The condition route's standing ear: the
        domain channel, a stand-up cycle before the
        wait, and a cycle on every notice the channel
        gathers (domain_serve_ear's form)."""
        self._condition_route_thread = start_ear(
            self, stop, name="signal-condition-route-cycle",
            application_name="serve-conditionroute",
            channels=(DOMAIN_CHANNEL,),
            cycle=self.derive_condition_route_cycle)
