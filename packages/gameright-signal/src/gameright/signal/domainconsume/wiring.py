from __future__ import annotations

"""- **The wiring consumer — retired as a central
  consumer; its act re-homed as
  :class:`WiringConsumer`.** Its act — watching for the
  events a stated due condition names, and firing when
  one lands — is consumption of state changes to
  trigger work, which under the flow law is a woken
  consumer's act, and its condition evaluation over
  standing state is a read-layer read. In this layer
  the conditions stand as data: a ``triggers`` row
  whose config names a watch (a standing view's row,
  by its natural key, and a field's expected standing)
  and a delivery (the desk, kind, and summary the
  firing announces in the outbox). A wake re-reads each
  standing condition against the read layer's views;
  where a condition stands met and unfired for that
  standing, the consumer fires — the outbox row and
  the trigger's success stamp in one transaction, the
  fired standing recorded on the trigger's own config
  so the same standing never fires twice. A firing
  that fails is a ``trigger_fires`` row carrying its
  error (failures are rows; the receipts rule as table
  shape), the success stamp left unwritten so a later
  wake retries. Its firing scope stands adopted whole
  (GR #1498): a pass that matched nothing records
  nothing.
"""
import json
from dataclasses import dataclass, field
from .notices import BoardRouteRefused, DOMAIN, WakeReread
from .results import WiringResult


#: A watch's panel: the standing view it reads, the
#: columns its natural key names, and the base table
#: whose sys_period versions the standing.
_WATCH_PANELS = {
    "issues": ("standing_issues", "issues"),
    "pull_requests": ("standing_pull_requests", "pull_requests"),
    "workers": ("standing_workers", "workers"),
}


class WiringConsumer(WakeReread):
    """The wiring consumer's act in the domain layer:
    stated due conditions over standing state, fired at
    the wake.

    A condition stands as a ``triggers`` row whose
    config carries a ``watch`` (a panel, the row's
    natural key, a field, the standing it must hold)
    and a ``deliver`` (the outbox row the firing
    announces). A trigger row carrying no watch is not
    this consumer's — the triggers table serves other
    machinery too — and stands skipped, never an error.
    """

    CHANNELS = (DOMAIN,)

    CONNECTION_NAME = "consumer-wiring"

    def _watched_row(self, watch):
        panel = _WATCH_PANELS.get(str(watch.get("panel") or ""))
        if panel is None:
            raise ValueError(
                f"the watch names no standing panel: "
                f"{watch.get('panel')!r} — the panels are "
                + ", ".join(sorted(_WATCH_PANELS)))
        view, table = panel
        if "name" in watch:
            row = self._row(
                f"SELECT * FROM {view} WHERE name = %s",
                (str(watch["name"]),))
        else:
            owner, _, name = str(watch.get("repo") or "").partition("/")
            row = self._row(
                f"SELECT * FROM {view} WHERE repo_owner = %s"
                " AND repo_name = %s AND number = %s",
                (owner, name, int(watch.get("number") or 0)))
        if row is None:
            return None, table
        version = self._row(
            f"SELECT lower(sys_period) AS version FROM {table}"
            " WHERE id = %s",
            (row["id"],),
        )
        return (row, str(version["version"]) if version else ""), table

    def _fire(self, result, trigger, row, version):
        config = trigger["config"] or {}
        deliver = config.get("deliver") or {}
        desk = str(deliver.get("desk") or "")
        name = trigger["name"]
        if not desk.strip():
            raise BoardRouteRefused(
                f"the wiring condition {name!r} names an empty "
                f"desk — an empty recipient is a defect in the "
                f"pass, not a delivery; no row is written")
        refs = {"trigger": name,
                "watch": config.get("watch") or {},
                "version": version,
                "source_key": f"wiring:{name}:{version}"}
        row_id = self._row(
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (desk, str(deliver.get("kind") or "wiring.fired"),
             str(deliver.get("summary") or ""), json.dumps(refs, sort_keys=True)),
        )
        fired_config = dict(config)
        fired_config["fired"] = {"version": version}
        self.db.execute(
            "UPDATE triggers SET last_success_at = clock_timestamp(),"
            " config = %s WHERE id = %s",
            (json.dumps(fired_config, sort_keys=True), trigger["id"]),
        )
        result.fired.append(name)
        return int(row_id["id"])

    def _evaluate(self, result, trigger):
        config = trigger["config"] or {}
        watch = config.get("watch")
        if not watch:
            return  # not this consumer's row; it stands
            # skipped, never an error
        found, _table = self._watched_row(watch)
        if found is None:
            return  # the watched row does not stand;
            # the condition cannot stand met
        row, version = found
        field = str(watch.get("field") or "")
        if row.get(field) != watch.get("equals"):
            return  # the standing is not the watched one
        fired = (config.get("fired") or {}).get("version")
        if fired == version:
            return  # this standing already fired; a
            # standing fires once
        try:
            self.db.execute("SAVEPOINT wiring_fire")
            self._fire(result, trigger, row, version)
            self.db.execute("RELEASE SAVEPOINT wiring_fire")
        except Exception as exc:
            self.db.execute("ROLLBACK TO SAVEPOINT wiring_fire")
            self.db.execute("RELEASE SAVEPOINT wiring_fire")
            self.db.execute(
                "INSERT INTO trigger_fires (trigger_id, error)"
                " VALUES (%s, %s)",
                (trigger["id"], str(exc)),
            )
            result.failures.append((trigger["name"], str(exc)))

    def _act(self, notices, dead):
        result = WiringResult(dead_letters=list(dead))

        def cycle():
            triggers = self._rows(
                "SELECT id, name, config FROM triggers ORDER BY id")
            for trigger in triggers:
                self._evaluate(result, trigger)
            return result

        return self._transact(cycle)
