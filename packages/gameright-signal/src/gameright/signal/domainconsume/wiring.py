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

  A condition's config is judged as it is read
  (GR #2045, the judge in ``triggerconfig`` — the
  same judge the write side's arming act refuses
  by): a config standing malformed in the table is
  refused per row, in plain words — a
  ``trigger_fires`` row naming the defect, the
  refusal stamped on the row's config in the fired
  stamp's own form so it stands once per config
  standing — and the pass continues over the
  remaining rows. Before that build a malformed
  config was a dead pass (a watch naming no panel
  raised out of the evaluation and failed the whole
  cycle, every condition behind it blocked) or a
  silent unarming (a field its view does not carry
  read as no standing, forever, stated nowhere).
"""
import json
from dataclasses import dataclass, field
from .. import triggerconfig
from .notices import BoardRouteRefused, DOMAIN, WakeReread
from .results import WiringResult


#: A watch's panel: the standing view it reads, the
#: columns its natural key names, and the base table
#: whose sys_period versions the standing. The map
#: stands in triggerconfig, where the arming act's
#: judge reads it too — one map, both sides.
_WATCH_PANELS = triggerconfig.PANELS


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
    A row carrying a watch stands judged: a malformed
    one is refused in plain words, per row, and never
    takes the pass down with it.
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

    def _refuse(self, result, trigger, defect):
        """Refuse one malformed condition, in plain
        words, per row (GR #2045): the failure stands
        as a ``trigger_fires`` row carrying the defect,
        and the refusal is stamped on the row's config
        under the config standing's fingerprint — so
        the refusal stands once per config standing, a
        changed config is judged afresh, and no wake
        re-records a refusal already standing. The
        pass continues; this row's condition simply
        does not stand armed."""
        config = trigger["config"] or {}
        if not isinstance(config, dict):
            config = {}  # the refusal's stamp stands on an
            # emptied config; the defect's own words in the
            # failure row are the malformed value's record
        fingerprint = triggerconfig.standing_fingerprint(config)
        standing = (config.get("refused") or {}).get("config")
        if standing == fingerprint:
            return  # this standing already stands refused,
            # in plain words, on its own row
        name = trigger["name"]
        try:
            self.db.execute("SAVEPOINT wiring_refuse")
            self.db.execute(
                "INSERT INTO trigger_fires (trigger_id, error)"
                " VALUES (%s, %s)",
                (trigger["id"], defect),
            )
            refused_config = dict(config)
            refused_config["refused"] = {
                "config": fingerprint, "defect": defect}
            self.db.execute(
                "UPDATE triggers SET config = %s WHERE id = %s",
                (json.dumps(refused_config, sort_keys=True),
                 trigger["id"]),
            )
            self.db.execute("RELEASE SAVEPOINT wiring_refuse")
        except Exception as exc:
            self.db.execute("ROLLBACK TO SAVEPOINT wiring_refuse")
            self.db.execute("RELEASE SAVEPOINT wiring_refuse")
            defect = f"{defect} (the refusal itself failed: {exc})"
        result.failures.append((name, defect))

    def _evaluate(self, result, trigger):
        config = trigger["config"] or {}
        if not isinstance(config, dict):
            self._refuse(result, trigger,
                          triggerconfig.judge_config(config))
            return
        watch = config.get("watch")
        if not watch:
            return  # not this consumer's row; it stands
            # skipped, never an error
        defect = triggerconfig.judge_config(config)
        if defect is not None:
            self._refuse(result, trigger, defect)
            return
        found, _table = self._watched_row(watch)
        if found is None:
            return  # the watched row does not stand;
            # the condition cannot stand met
        row, version = found
        field = str(watch.get("field") or "")
        defect = triggerconfig.judge_watch(watch, fields=set(row))
        if defect is not None:
            self._refuse(result, trigger, defect)
            return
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
        # The grain is the trigger (GR #2867): the
        # standing triggers are enumerated under a read
        # that commits first, and each trigger's
        # evaluation runs in its own transaction — its
        # savepoints stand inside that span exactly as
        # they stood inside the pass's, and a cycle
        # resting mid-pass holds no lock past the
        # trigger it stands on.
        result = WiringResult(dead_letters=list(dead))
        triggers = self._rows(
            "SELECT id, name, config FROM triggers ORDER BY id")
        self.db.commit()
        for trigger in triggers:
            self._transact(
                lambda trigger=trigger:
                self._evaluate(result, trigger))
        return result
