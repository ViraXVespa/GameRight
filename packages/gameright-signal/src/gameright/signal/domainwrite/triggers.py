from __future__ import annotations
import json
from .. import triggerconfig


class TriggerWrites:
    """The triggers table's write side beside the
    receipts writer (``trigger_firing``, standing in
    worktrees.py where the cutover landed it): the
    producer rows' firings there, the wiring
    conditions' arming here."""

    def trigger_arm(self, name: str, config: dict) -> list[str]:
        """State one wiring condition on its trigger
        row (GR #2045): the arming act the design
        always named and the system never carried —
        until this build, a condition could be stated
        only by a hand writing the row, so no condition
        stood stated anywhere and the wiring consumer
        ran unarmed with nothing stating it.

        The config is judged before anything is
        written, by the one judge (``triggerconfig``,
        the same judge the consumer refuses by), with
        the watch's field judged against the standing
        view's own columns as the layer carries them:
        a malformed config is refused in plain words —
        the judge's own words, raised — and no row is
        written. A row standing under the name gains
        the config whole (insert-or-update by name, in
        this act's one transaction, its notice fired
        inside it — the arming itself wakes the
        consumer, which judges the condition at the
        wake like every standing one).

        A re-arming that restates the standing watch
        and deliver exactly writes nothing and keeps
        the row's stamps: a condition's fired standing
        is its own, and restating its terms does not
        re-fire a standing already fired. A re-arming
        that changes the watch or the deliver states a
        new condition on the row: the stamps fall, and
        the changed condition's first met standing
        fires in its own right."""
        name = str(name or "").strip()
        if not name:
            raise ValueError(
                "the arming names no trigger — a condition "
                "stands on a named row, and this act was "
                "handed no name to stand it on")

        def act() -> list[str]:
            watch = (config or {}).get("watch") or {}
            panel = triggerconfig.PANELS.get(
                str(watch.get("panel") or ""))
            fields = None
            if panel is not None:
                fields = {
                    row[0]
                    for row in self.db.execute(
                        "SELECT column_name FROM"
                        " information_schema.columns"
                        " WHERE table_name = %s",
                        (panel[0],),
                    ).fetchall()
                }
            defect = triggerconfig.judge_config(config, fields)
            if defect is not None:
                raise ValueError(defect)
            row = self.db.execute(
                "SELECT id, config FROM triggers WHERE name = %s",
                (name,),
            ).fetchone()
            if row is None:
                trigger_id = int(self.db.execute(
                    "INSERT INTO triggers (name, config)"
                    " VALUES (%s, %s) RETURNING id",
                    (name, json.dumps(config, sort_keys=True)),
                ).fetchone()[0])
                self._note("triggers", trigger_id, name)
                return ["trigger.armed"]
            trigger_id, standing = int(row[0]), row[1] or {}
            if standing.get("watch") == config.get("watch") \
                    and standing.get("deliver") \
                    == config.get("deliver"):
                return ["trigger.standing"]
            self.db.execute(
                "UPDATE triggers SET config = %s WHERE id = %s",
                (json.dumps(config, sort_keys=True), trigger_id),
            )
            self._note("triggers", trigger_id, name)
            return ["trigger.armed"]

        return self._transact(act)
