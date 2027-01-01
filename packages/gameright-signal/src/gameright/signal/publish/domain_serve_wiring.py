from __future__ import annotations

import json
import threading

from .. import triggerconfig
from ..domainconsume.notices import BoardRouteRefused
from ..domainconsume.results import WiringResult
from ..domainwrite import DOMAIN_CHANNEL
from .domain_serve_ear import dict_row, dict_rows, start_ear


#: A watch's panel: the standing view it reads, the
#: columns its natural key names, and the base table
#: whose sys_period versions the standing. The map
#: stands in triggerconfig, where the arming act's
#: judge reads it too — one map, both sides.
_WATCH_PANELS = triggerconfig.PANELS


class DomainServeWiring:
    """The wiring cycle in the serve's estate
    (GR #3085 — the WiringConsumer's pass, re-homed
    beside the database in GR #3040 leg 6's ear form,
    as its four siblings were in leg 7 and the
    detection cycle was in GR #3051).

    The pass is the consumer's, behaviour for
    behaviour: the conditions stand as data — a
    ``triggers`` row whose config names a watch (a
    standing view's row, by its natural key, and a
    field's expected standing) and a delivery (the
    desk, kind, and summary the firing announces in
    the outbox). A cycle re-reads each standing
    condition against the read layer's views; where
    a condition stands met and unfired for that
    standing, the cycle fires — the outbox row and
    the trigger's success stamp in one transaction,
    the fired standing recorded on the trigger's own
    config so the same standing never fires twice. A
    firing that fails is a ``trigger_fires`` row
    carrying its error, the success stamp left
    unwritten so a later wake retries. A pass that
    matched nothing records nothing (GR #1498).

    A condition's config is judged as it is read
    (GR #2045, the judge in ``triggerconfig`` — the
    same judge the write side's arming act refuses
    by): a config standing malformed in the table is
    refused per row, in plain words — a
    ``trigger_fires`` row naming the defect, the
    refusal stamped on the row's config in the fired
    stamp's own form so it stands once per config
    standing — and the pass continues over the
    remaining rows. A trigger row carrying no watch
    is not this cycle's — the triggers table serves
    other machinery too — and stands skipped, never
    an error.

    The want this course answers: the pass's only
    production standing was a VM runner unit, retired
    by GR #3040 leg 7's boot set after it exited on a
    tunnel drop; leg 7 re-homed the four sibling
    consumers' cycles into this estate and not this
    one, so no process judged the standing triggers
    against the live layer — every pr.settled
    registration armed since GR #3035 stood unjudged,
    its delivery never written (the case study stands
    whole on GR #3021). The retired unit stays
    retired; this cycle is the pass's one standing.

    The estate's mapping of the consumer's
    discipline: the cycle's acts run on the serve's
    write connection under the write lock, where the
    consumer's acting connection stood. The standing
    triggers are enumerated under a read that commits
    first, and each trigger's evaluation runs in its
    own transaction on that connection — its
    savepoints standing inside that span exactly as
    they stood inside the consumer's per-trigger
    form — so a cycle resting mid-pass holds no lock
    past the trigger it stands on (GR #2867's grain,
    the estate's per-item form). The ear is the
    estate's (domain_serve_ear): its own connection,
    named as the consumer's connections were named
    (consumer-wiring, GR #1692), the stand-up re-read
    at its stand, no cadence under it."""

    def derive_wiring_cycle(self) -> WiringResult:
        """One wiring cycle: the standing triggers
        enumerated, and each judged in its own
        transaction — the conditions that stand met
        and unfired fired, the malformed refused per
        row. Returns the cycle's record — the
        conditions fired and the firings and refusals
        that failed, each with its error."""
        result = WiringResult()
        with self._write_lock:
            triggers = dict_rows(
                self._write_db,
                "SELECT id, name, config FROM triggers"
                " ORDER BY id")
            # The enumeration's read stands whole in
            # memory; its transaction closes here,
            # before any trigger is judged: each
            # trigger's evaluation is its own
            # transaction, so nothing the evaluations
            # do rides the read's locks.
            self._write_db.commit()
            for trigger in triggers:
                self._judge_trigger(result, trigger)
        return result

    def _judge_trigger(self, result, trigger):
        """One trigger's evaluation, in its own
        transaction on the write connection under the
        write lock: the evaluation's writes — a
        firing, or a refusal — stand or fall together
        with that trigger alone. A failure closes the
        trigger's transaction alone and raises: the
        triggers already judged stand committed, the
        triggers unattempted stand for the next
        cycle's re-read."""
        db = self._write_db
        try:
            self._evaluate(result, trigger)
            db.commit()
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass  # a lost connection has nothing
                # to roll back; the failure is the
                # record
            raise

    def _watched_row(self, watch):
        panel = _WATCH_PANELS.get(str(watch.get("panel") or ""))
        if panel is None:
            raise ValueError(
                f"the watch names no standing panel: "
                f"{watch.get('panel')!r} — the panels are "
                + ", ".join(sorted(_WATCH_PANELS)))
        view, table = panel
        db = self._write_db
        if "name" in watch:
            row = dict_row(
                db,
                f"SELECT * FROM {view} WHERE name = %s",
                (str(watch["name"]),))
        else:
            owner, _, name = str(watch.get("repo") or "").partition("/")
            row = dict_row(
                db,
                f"SELECT * FROM {view} WHERE repo_owner = %s"
                " AND repo_name = %s AND number = %s",
                (owner, name, int(watch.get("number") or 0)))
        if row is None:
            return None, table
        version = dict_row(
            db,
            f"SELECT lower(sys_period) AS version FROM {table}"
            " WHERE id = %s",
            (row["id"],),
        )
        return (row, str(version["version"]) if version else ""), table

    def _fire_condition(self, result, trigger, row, version):
        db = self._write_db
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
        row_id = dict_row(
            db,
            "INSERT INTO deliveries (desk, kind, summary, refs)"
            " VALUES (%s, %s, %s, %s) RETURNING id",
            (desk, str(deliver.get("kind") or "wiring.fired"),
             str(deliver.get("summary") or ""), json.dumps(refs, sort_keys=True)),
        )
        fired_config = dict(config)
        fired_config["fired"] = {"version": version}
        db.execute(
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
        db = self._write_db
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
            db.execute("SAVEPOINT wiring_refuse")
            db.execute(
                "INSERT INTO trigger_fires (trigger_id, error)"
                " VALUES (%s, %s)",
                (trigger["id"], defect),
            )
            refused_config = dict(config)
            refused_config["refused"] = {
                "config": fingerprint, "defect": defect}
            db.execute(
                "UPDATE triggers SET config = %s WHERE id = %s",
                (json.dumps(refused_config, sort_keys=True),
                 trigger["id"]),
            )
            db.execute("RELEASE SAVEPOINT wiring_refuse")
        except Exception as exc:
            db.execute("ROLLBACK TO SAVEPOINT wiring_refuse")
            db.execute("RELEASE SAVEPOINT wiring_refuse")
            defect = f"{defect} (the refusal itself failed: {exc})"
        result.failures.append((name, defect))

    def _evaluate(self, result, trigger):
        db = self._write_db
        config = trigger["config"] or {}
        if not isinstance(config, dict):
            self._refuse(result, trigger,
                          triggerconfig.judge_config(config))
            return
        watch = config.get("watch")
        if not watch:
            return  # not this cycle's row; it stands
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
            db.execute("SAVEPOINT wiring_fire")
            self._fire_condition(result, trigger, row, version)
            db.execute("RELEASE SAVEPOINT wiring_fire")
        except Exception as exc:
            db.execute("ROLLBACK TO SAVEPOINT wiring_fire")
            db.execute("RELEASE SAVEPOINT wiring_fire")
            db.execute(
                "INSERT INTO trigger_fires (trigger_id, error)"
                " VALUES (%s, %s)",
                (trigger["id"], str(exc)),
            )
            result.failures.append((trigger["name"], str(exc)))

    def start_wiring_cycle(self, stop: threading.Event) -> None:
        """The wiring cycle's standing ear: the
        domain channel, a stand-up cycle before the
        wait, and a cycle on every notice the channel
        gathers (domain_serve_ear's form). Its
        connection stands under the consumer's own
        name — the name the layer's connection census
        has carried for this pass since GR #1692."""
        self._wiring_thread = start_ear(
            self, stop, name="signal-wiring-cycle",
            application_name="consumer-wiring",
            channels=(DOMAIN_CHANNEL,),
            cycle=self.derive_wiring_cycle)
