from __future__ import annotations
import json
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_connect


def _stated_standing(value):
    """The standing an ``--equals`` names, read as the
    data it states (GR #3021): the command's argument
    arrives as text, and a text standing can never
    stand equal to a non-text field's value — a watch
    on a boolean or numeric field armed through this
    form stood armed and silently never fired, the
    species the arming judge exists to refuse. An
    argument that reads as a JSON scalar — true,
    false, a number, null — stands as that value;
    any other text stands as itself, so the text
    standings the standing population names (a state,
    a name) read exactly as they read before."""
    if not isinstance(value, str):
        return value
    try:
        parsed = json.loads(value)
    except ValueError:
        return value
    if parsed is None or isinstance(parsed, (bool, int, float)):
        return parsed
    return value


def _watch_line(name: str, config: dict) -> str:
    watch = config.get("watch") or {}
    deliver = config.get("deliver") or {}
    if "name" in watch:
        key = f"name {watch.get('name')!r}"
    else:
        key = f"{watch.get('repo')}#{watch.get('number')}"
    line = (
        f"{name}: watch {watch.get('panel')} {key},"
        f" {watch.get('field')} = {watch.get('equals')!r}"
        f" → deliver to {deliver.get('desk')}"
        f" ({deliver.get('kind') or 'wiring.fired'})")
    fired = (config.get("fired") or {}).get("version")
    if fired:
        line += f"; fired for standing {fired}"
    refused = config.get("refused") or {}
    if refused:
        line += f"; REFUSED standing: {refused.get('defect')}"
    return line


def trigger_arm_cmd(ctx) -> tuple[str, dict]:
    """The wiring arming act (GR #2045): state one
    condition on its trigger row, or — with no watch
    named — read the population's standing back.

    With a watch named (a panel, its row, a field, the
    standing it must hold) and a delivery (the desk the
    firing announces to), the act states the condition
    through the write side's arming act: judged before
    anything is written, refused in plain words where
    it stands malformed, and read back from the row
    itself as the act's evidence. With no watch named,
    the command is the armed state's read: every
    trigger row's standing in one line each — a
    condition's watch and delivery, a producer row's
    bare standing — under the output principle (the
    population is small and bounded by the table
    itself). The DSN comes from --dsn, from a
    deployment that declares the domain layer, or from
    the DSN environment variable; it is never printed.
    """
    db, refusal = _relay_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        args = ctx.args
        panel = getattr(args, "panel", None)
        if not panel:
            rows = db.execute(
                "SELECT name, config, last_success_at"
                " FROM triggers ORDER BY id").fetchall()
            lines = []
            for name, config, success in rows:
                config = config or {}
                if config.get("watch"):
                    lines.append(_watch_line(name, config))
                else:
                    lines.append(
                        f"{name}: no condition stands on this"
                        f" row — its standing is its own"
                        f" machinery's (last success"
                        f" {success or 'never'})")
            if not lines:
                lines = ["no trigger rows stand in the layer"]
            armed = sum(
                1 for _n, c, _s in rows if (c or {}).get("watch"))
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"ok": True, "rows": len(rows),
                        "armed": armed}))
        from .. import domainwrite

        watch: dict = {"panel": panel,
                       "field": getattr(args, "field", None),
                       "equals": _stated_standing(
                           getattr(args, "equals", None))}
        watch_name = getattr(args, "watch_name", None)
        if watch_name:
            watch["name"] = watch_name
        else:
            watch["repo"] = getattr(args, "repo", None)
            number = getattr(args, "number", None)
            watch["number"] = number
        config = {
            "watch": watch,
            "deliver": {
                "desk": getattr(args, "desk", None),
                "kind": getattr(args, "kind", None)
                or "wiring.fired",
                "summary": getattr(args, "summary", None) or "",
            },
        }
        name = str(getattr(args, "name", "") or "")
        writer = domainwrite.DomainWriter(db)
        try:
            writes = writer.trigger_arm(name, config)
        except ValueError as refused:
            return _emit(ctx, Found(
                lines=[f"the arming is refused: {refused}"],
                status="FAIL", fields={"ok": False}))
        row = db.execute(
            "SELECT config FROM triggers WHERE name = %s",
            (name,)).fetchone()
        standing = (row[0] if row else {}) or {}
        verb = ("already stands armed in that form"
                if writes == ["trigger.standing"] else "armed")
        return _emit(ctx, Found(
            lines=[f"{name} {verb}:",
                   _watch_line(name, standing)],
            status="PASS",
            fields={"ok": True, "writes": writes}))
    finally:
        db.close()
