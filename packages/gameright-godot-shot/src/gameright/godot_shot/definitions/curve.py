from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .capture import shot_root_arg


def register_curve(registry: Registry) -> None:
    registry.register(
        Command(
            name="curve",
            group="shot",
            help="Playtest curve (restored from the demo's perf curve): reads run records from a SQLite playtest db and prints the floor/cycle, weapon/skill, weapon/floor and combat-affix slices plus the level-gap histogram. Table, column, stat and weapon names come from a JSON config; the db path from the config or --db. Reads only.",
            handler="gameright.godot_shot.curve.cmd:curve_cmd",
            args=(
                shot_root_arg,
                Arg("config", help="JSON config naming the db, table, body column, field names, death values, weapon skills and combat stats."),
                Arg("db", help="SQLite playtest db; overrides the config's db."),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_curve
