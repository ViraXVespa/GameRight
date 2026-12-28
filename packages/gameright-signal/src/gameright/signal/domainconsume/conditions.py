from __future__ import annotations
from datetime import datetime, timedelta, timezone
from .. import (claiming, domainassign, domainorder,
               domainshadow, domainwake)


class ConditionFiring:
    def _fire_conditions(self, result):
        # The firing set is stated once, on the
        # conditions' own declarations (GR #2046's
        # discipline; the declarations' home since
        # GR #2356), composed onto the reconciler
        # (DomainReconciler._FIRING_CONDITIONS):
        # this list is read from it, never
        # restated here — the set stood stated twice,
        # one statement dead, until the pass read its
        # own.
        marks = ", ".join(["%s"] * len(self._FIRING_CONDITIONS))
        rows = self._rows(
            "SELECT condition, \"table\", row_id, key,"
            " ground, since FROM standing_conditions"
            f" WHERE condition IN ({marks})"
            " ORDER BY condition, row_id",
            tuple(self._FIRING_CONDITIONS))
        instances = [dict(row) for row in rows]
        counts = self._row(
            "SELECT (SELECT count(*) FROM"
            " presentation_workers) AS composed,"
            " (SELECT count(*) FROM"
            " standing_current_workers) AS standing,"
            " (SELECT max(generation) FROM"
            " presentation_refreshes) AS generation,"
            " (SELECT max(refreshed_at) FROM"
            " presentation_refreshes) AS refreshed,"
            " ((SELECT max(refreshed_at) FROM"
            " presentation_refreshes) < clock_timestamp()"
            " - interval '300 seconds') AS past_bound")
        if (counts is not None and counts["past_bound"]
                and counts["composed"] != counts["standing"]):
            # The census condition's count form (GR
            # #1946), evaluated by the pass: the view
            # stands before the prepared panels in the
            # read layer's standing order, so the count
            # comparison — composed panel against the
            # standing set it prepares — is the pass's
            # to make, past the same freshness bound.
            instances.append({
                "condition": "census-disagreement",
                "table": "presentation_state",
                "row_id": int(counts["generation"] or 0),
                "key": "presentation-workers",
                "ground": (
                    f"the composed workers panel carries "
                    f"{counts['composed']} rows; the standing"
                    f" set carries {counts['standing']} — the"
                    f" composition disagrees with the"
                    f" database"),
                "since": counts["refreshed"],
            })
        for instance in instances:
            since = instance["since"]
            since_iso = (since.isoformat()
                         if since is not None else "")
            if instance["key"] == "presentation":
                # The freshness instance is the stale
                # composition itself: movements landing
                # behind it do not make it a new
                # instance, or a dead refresher under an
                # active house would fire per movement.
                instance_key = f"generation:{instance['row_id']}"
            elif instance["key"] == "presentation-workers":
                instance_key = f"generation:{instance['row_id']}"
            else:
                instance_key = since_iso
            already = self._row(
                "SELECT id FROM wake_entries"
                " WHERE kind = %s AND subject = %s"
                " AND refs ->> 'condition' = %s"
                " AND refs ->> 'instance' = %s",
                (domainwake.KIND_STANDING_CONDITION,
                 instance["key"], instance["condition"],
                 instance_key))
            if already is not None:
                continue
            worker_id = None
            pull_request_id = None
            if instance["table"] == "workers":
                worker_id = int(instance["row_id"])
            elif instance["table"] == "pull_requests":
                # The stale-course instance (GR #1976):
                # the row the wake names is the pull
                # request itself, carried on the wake's
                # own column so the standing consumer
                # reads its subject without parsing the
                # key.
                pull_request_id = int(instance["row_id"])
            elif instance["table"] == "resource_queue":
                holder = self._row(
                    "SELECT worker_id FROM resource_queue"
                    " WHERE id = %s",
                    (int(instance["row_id"]),))
                if holder is not None:
                    worker_id = holder["worker_id"]
            refs = {
                "condition": instance["condition"],
                "table": instance["table"],
                "row_id": int(instance["row_id"]),
                "instance": instance_key,
                "since": since_iso,
                "ground": instance["ground"],
            }
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_STANDING_CONDITION,
                instance["key"], worker_id=worker_id,
                pull_request_id=pull_request_id,
                refs=refs)
            self.db.execute(
                "SELECT pg_notify(%s, %s)",
                (domainwake.WAKE_CHANNEL,
                 domainwake.wake_payload(
                     wake_id, instance["key"])))
            result.fired.append(instance["key"])
        self._escalate_unconsumed_stops(instances, result)

    def _escalate_unconsumed_stops(self, instances, result):
        # The escalation tier, generalized (GR #2254;
        # GR #2201's systemic-red tier is its first
        # species, folded into this form — no second
        # generation of the tier stands): the desk leg
        # fires in the act, above; a stop in the
        # escalation set (DomainReconciler.
        # _ESCALATING_CONDITIONS, composed there from
        # the kinds' declared lead-ins)
        # still standing past the standing hour — the
        # wake fabric's own unclaimed bound, the one
        # wake-undisposed pictures (GR #2134), derived
        # on GR #2182's record from GR #1365's measured
        # longest live silence — escalates to the
        # Author as a decision: a second wake for the
        # same instance, its refs carrying the
        # escalation, which the wake panel's
        # derivation routes to the repository owner
        # (GR #2256; the exception form is GR #2184).
        # Unconsumed reads on the condition's
        # standing, not on the desk wake's paperwork:
        # a desk that disposed the wake while its stop
        # still stands is escalated on the standing.
        # The bound is per species, as GR #2254's card
        # charges: the standing hour past the kind's
        # own naming lead-in (the span its condition
        # already waits inside its since — the
        # course-silence hour), so the desk's hour
        # runs from its summons for every kind, the
        # held seat's and the board stop's since being
        # the stop itself. The third tier — the
        # Author, on her own surface — stands stated
        # in the design record and is not the pass's
        # to fire.
        now = datetime.now(timezone.utc)
        for instance in instances:
            lead = self._ESCALATING_CONDITIONS.get(
                instance["condition"])
            if lead is None:
                continue
            since = instance["since"]
            if (since is None
                    or now - since <= lead + timedelta(hours=1)):
                continue
            since_iso = since.isoformat()
            esc_instance = since_iso + ":escalated"
            already = self._row(
                "SELECT id FROM wake_entries"
                " WHERE kind = %s AND subject = %s"
                " AND refs ->> 'condition' = %s"
                " AND refs ->> 'instance' = %s",
                (domainwake.KIND_STANDING_CONDITION,
                 instance["key"], instance["condition"],
                 esc_instance))
            if already is not None:
                continue
            worker_id = None
            pull_request_id = None
            if instance["table"] == "workers":
                worker_id = int(instance["row_id"])
            elif instance["table"] == "pull_requests":
                pull_request_id = int(instance["row_id"])
            refs = {
                "condition": instance["condition"],
                "table": instance["table"],
                "row_id": int(instance["row_id"]),
                "instance": esc_instance,
                "since": since_iso,
                "ground": (
                    instance["ground"]
                    + " — the stop stands uncleared past"
                    " the standing hour, unconsumed; the"
                    " condition escalates to the Author"
                    " as a decision (GR #2254)"),
                "escalated": "author",
            }
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_STANDING_CONDITION,
                instance["key"], worker_id=worker_id,
                pull_request_id=pull_request_id,
                refs=refs)
            self.db.execute(
                "SELECT pg_notify(%s, %s)",
                (domainwake.WAKE_CHANNEL,
                 domainwake.wake_payload(
                     wake_id, instance["key"])))
            result.fired.append(instance["key"])
