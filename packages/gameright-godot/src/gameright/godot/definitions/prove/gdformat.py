from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .script_cap import prove_root


def _register_gdformat(registry: Registry) -> None:
    registry.register(
        Command(
            name="format",
            group="prove",
            help="Format check (gdtoolkit): every .gd in the tree against gdformat's --check reading, findings reported under the output contract — read-only, nothing is reformatted, and there is no fixing form. gdformat is a declared external program of the godot toolset (see prove deps); without it the check reports the declared-not-installed state instead of checking.",
            handler="gameright.godot.prove:format_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=24, help="Max finding rows printed; the counts always cover all (default 24)."),
                Arg("timeout", type="int", default=120, help="Seconds allowed for the gdformat run (default 120)."),
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="style",
            group="prove",
            help="Style lint (gdtoolkit): gdlint's findings over every .gd in the tree, each row carrying the file, line, rule and the program's words — read-only. gdlint is a declared external program of the godot toolset (see prove deps); without it the check reports the declared-not-installed state instead of checking.",
            handler="gameright.godot.prove:style_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=24, help="Max finding rows printed; the counts always cover all (default 24)."),
                Arg("timeout", type="int", default=120, help="Seconds allowed for the gdlint run (default 120)."),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_gdformat
