from __future__ import annotations

import threading

from gameright.core.found.codemaprows import row_slug

from .. import domainwake
from ..domainconsume.notices import DESIGN, STATE
from ..domainconsume.results import DivergenceResult
from .domain_serve_ear import dict_row, dict_rows, start_ear


class DomainServeDivergence:
    """The divergence cycle in the serve's estate
    (GR #3146 — Course 5's divergence wakes, on the
    SQL Design desk's verdict: Beautiful in the ruled
    form).

    A divergence is not a write: no row event stands
    for a trigger to stand on (GR #3072's Q6, fenced
    to this course). What travels is the firing that
    already stands — a design write fires the design
    channel, a state write the state channel — and
    this cycle stands on both. Its cycle re-reads the
    divergence derivation where it stands (GR #3071's
    standings views, ``state.area_divergences`` and
    ``state.step_divergences`` — read in place, the
    derivation the whole of the currency question,
    statement 113) and routes each newly standing
    instance to its desk for triage.

    Newly standing is judged in the layer's standing
    wake record, never in a record of the cycle's own:
    the routing writes a wake of the divergence kind
    keyed on the instance — the area (or the job and
    step, at step grain), the divergence's kind, and
    the moment it opened as the derivation states it —
    and an instance carrying a wake of this kind
    routes no second time, whatever the wake's
    disposition. A divergence that closes and re-opens
    is a new instance and routes afresh; one standing
    continuously routes once. The wake is a delivery
    record, not a currency check: it answers "was this
    divergence routed", never "is it current" —
    currency is re-read from the derivation at the
    asking, every cycle. Routing the whole standing
    set on every firing stands refused in the verdict:
    it would make every desk re-receive every standing
    divergence on every unrelated write on two
    channels.

    The wake carries keys, never the derivation's
    prose: the area key and the divergence kind as the
    view states it; the ground text is read by the
    triage the wake wakes, never parsed by the wake.
    The desk derives through the routes join (gate
    item 2, as verdicted — GR #3145 lands no
    subscription to read): at area grain, the area key
    → the code-map row → its door (the routes record's
    systems, keyed by the core map's slug rule) → the
    door's owner standing in the routes record — the
    desk standing for that door. At step grain, the
    worker's desk from ``standing_workers``, the
    condition route's derivation. An instance whose
    derivation yields no desk writes nothing and stands
    in the cycle's record with its ground — an empty
    recipient is a defect in the pass, not a delivery
    (GR #1598's discipline, carried whole).

    The step view carries no moment, so a step
    instance keys on its stated tuple (the worker, the
    routing, the unit, the kind): the grain the
    derivation itself states, named here rather than
    rounded up to the area grain's form.

    The grain is the instance (the wiring and
    detection cycles' form): the standing instances
    are enumerated under a read that commits first,
    and each instance's dedupe read, routing
    derivation, and wake write run in that instance's
    own transaction on the serve's write connection
    under the write lock, the wake's notice fired
    inside the write's own transaction. The ear is
    the estate's shared ear: its own connection, the
    stand-up re-read at its stand, no cadence under
    it."""

    def derive_divergence_cycle(self) -> DivergenceResult:
        """One divergence cycle: the derivation's
        standing instances re-read at both grains, and
        one divergence wake routed per instance
        standing without one. Returns the cycle's
        record — the instances routed (each with the
        desk its routing derived and the wake's id),
        the instances deduped against a wake already
        standing for them, and the instances no desk
        owns in the layer's naming."""
        result = DivergenceResult()
        with self._write_lock:
            area_rows = dict_rows(
                self._write_db,
                "SELECT slug, kind, row_at, statement_at,"
                " account_at FROM state.area_divergences"
                " ORDER BY slug, kind, row_at, statement_at")
            step_rows = dict_rows(
                self._write_db,
                "SELECT worker_id, worker, routing, unit,"
                " kind FROM state.step_divergences"
                " ORDER BY worker_id, routing, unit, kind")
            # The enumeration's reads stand whole in
            # memory; their transaction closes here,
            # before any instance is routed: each
            # routing is its own transaction, so nothing
            # the routings do rides the reads' locks.
            self._write_db.commit()
        for instance in self._area_instances(area_rows):
            self._route_divergence_instance(result, instance)
        for instance in self._step_instances(step_rows):
            self._route_divergence_instance(result, instance)
        return result

    def _area_instances(self, rows):
        """The area grain's instances, grouped from
        the derivation's rows: one instance per (area,
        kind) standing — its opened moment the first
        design moment the group states (a statement
        row's own moment, a restatement row's row
        moment), the moment the divergence opened as
        the derivation states it. A later design move
        on the same standing is the same instance
        continuing, not a new opening."""
        groups = {}
        for row in rows:
            key = (str(row["slug"]), str(row["kind"]))
            moment = (row["statement_at"]
                      if row["statement_at"] is not None
                      else row["row_at"])
            group = groups.get(key)
            if group is None:
                group = groups[key] = {
                    "grain": "area",
                    "slug": key[0],
                    "kind": key[1],
                    "opened": moment,
                    "account_at": row["account_at"],
                }
            elif moment < group["opened"]:
                group["opened"] = moment
        return [groups[key] for key in sorted(groups)]

    def _step_instances(self, rows):
        """The step grain's instances, one per
        derivation row: the view states no moment, so
        the instance keys on the stated tuple — the
        worker, the routing, the unit, the kind."""
        return [{
            "grain": "step",
            "worker_id": int(row["worker_id"]),
            "worker": str(row["worker"]),
            "routing": str(row["routing"]),
            "unit": str(row["unit"]),
            "kind": str(row["kind"]),
        } for row in rows]

    def _route_divergence_instance(self, result, instance):
        """One instance's routing, in its own
        transaction on the write connection under the
        write lock: its dedupe read, its desk
        derivation, and the wake write they guard
        together. A failure closes the instance's
        transaction alone and raises: the instances
        already routed stand committed, the instances
        unattempted stand for the next cycle's
        re-read."""
        with self._write_lock:
            db = self._write_db
            try:
                self._route_divergence(result, instance)
                db.commit()
            except Exception:
                try:
                    db.rollback()
                except Exception:
                    pass  # a lost connection has nothing
                    # to roll back; the failure is the
                    # record
                raise

    def _route_divergence(self, result, instance):
        db = self._write_db
        if instance["grain"] == "area":
            key = instance["slug"]
            instance_key = instance["opened"].isoformat()
            standing = dict_row(
                db,
                "SELECT id FROM wake_entries"
                " WHERE kind = %s AND subject = %s"
                " AND refs ->> 'grain' = 'area'"
                " AND refs ->> 'kind' = %s"
                " AND refs ->> 'instance' = %s",
                (domainwake.KIND_DIVERGENCE, key,
                 instance["kind"], instance_key))
        else:
            key = instance["worker"]
            instance_key = (
                f"{instance['routing']}:{instance['unit']}"
                f":{instance['kind']}")
            standing = dict_row(
                db,
                "SELECT id FROM wake_entries"
                " WHERE kind = %s AND worker_id = %s"
                " AND refs ->> 'grain' = 'step'"
                " AND refs ->> 'kind' = %s"
                " AND refs ->> 'instance' = %s",
                (domainwake.KIND_DIVERGENCE,
                 instance["worker_id"], instance["kind"],
                 instance_key))
        if standing is not None:
            result.deduped += 1
            return
        if instance["grain"] == "area":
            desk, join, door, ground = self._area_desk(instance)
        else:
            desk, join, door, ground = self._step_desk(instance)
        if desk is None or not str(desk).strip():
            result.unrouted.append(
                (instance["grain"], key, ground))
            return
        if instance["grain"] == "area":
            refs = {"grain": "area",
                    "area": instance["slug"],
                    "kind": instance["kind"],
                    "instance": instance_key,
                    "account_at":
                        instance["account_at"].isoformat(),
                    "door": door,
                    "desk": desk,
                    "join": join}
            wake_id = domainwake.record_wake(
                db, domainwake.KIND_DIVERGENCE, key,
                refs=refs)
        else:
            refs = {"grain": "step",
                    "worker": instance["worker"],
                    "routing": instance["routing"],
                    "unit": instance["unit"],
                    "kind": instance["kind"],
                    "instance": instance_key,
                    "desk": desk,
                    "join": join}
            wake_id = domainwake.record_wake(
                db, domainwake.KIND_DIVERGENCE, key,
                worker_id=instance["worker_id"],
                refs=refs)
        # The wake notice fires inside the write's own
        # transaction, delivered at its commit — the
        # write side's discipline, carried by the cycle
        # that writes a wake row of its own.
        db.execute(
            "SELECT record_notice(%s, %s)",
            (domainwake.WAKE_CHANNEL,
             domainwake.wake_payload(wake_id, key)))
        result.routed.append(
            (instance["grain"], key, desk, wake_id))

    def _area_desk(self, instance):
        """The desk standing for one area instance,
        through the routes join: (desk, join, door,
        ground) — the desk, the join that yielded it,
        and the door it yielded it through, or (None,
        join, door, ground) where the routes record
        assigns the area to no desk. The join: the
        area key → the routes record's systems, keyed
        by the core map's slug rule (the routes
        family's own derivation, GR #3065's read) →
        the door → the door's owner standing in the
        routes record, the desk standing for that door
        (statement 134: the level and owner stand as
        data on the door's row)."""
        db = self._write_db
        systems = dict_rows(
            db,
            "SELECT door, system FROM"
            " design.routes_door_systems ORDER BY door, ordinal")
        door_of = {}
        for row in systems:
            door_of[row_slug(str(row["system"]))] = str(row["door"])
        door = door_of.get(instance["slug"])
        if door is None:
            return (None, "routes-join", "",
                    "no door in the routes record governs "
                    "the area")
        owner = dict_row(
            db,
            "SELECT owner FROM design.routes_doors"
            " WHERE door = %s",
            (door,))
        if owner is None or not str(owner["owner"]).strip():
            return (None, "routes-join", door,
                    "the routes record stands no owner "
                    "for the area's door")
        return (str(owner["owner"]), "routes-join", door, "")

    def _step_desk(self, instance):
        """The desk standing for one step instance:
        the worker's desk from ``standing_workers``
        (the condition route's derivation) — (desk,
        join, door, ground), the door standing empty
        at this grain, or (None, join, door, ground)
        where no standing worker names the row's
        worker."""
        worker = dict_row(
            self._write_db,
            "SELECT desk_name FROM standing_workers"
            " WHERE id = %s",
            (instance["worker_id"],))
        if worker is None or not worker["desk_name"]:
            return (None, "standing-workers-desk", "",
                    "no standing worker names the "
                    "instance's worker")
        return (worker["desk_name"],
                "standing-workers-desk", "", "")

    def start_divergence_cycle(self, stop: threading.Event) -> None:
        """The divergence cycle's standing ear: the
        design and state channels — the two channels a
        divergence can open under, each write on either
        side already firing its own — a stand-up cycle
        before the wait, and a cycle on every notice
        the channels gather (the shared ear's form).
        Its connection stands under the cycle's own
        name, in the consumer form's naming."""
        self._divergence_thread = start_ear(
            self, stop, name="signal-divergence-cycle",
            application_name="consumer-divergence",
            channels=(DESIGN, STATE),
            cycle=self.derive_divergence_cycle)
