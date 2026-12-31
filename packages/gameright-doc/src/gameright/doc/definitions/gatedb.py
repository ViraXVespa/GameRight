"""The approval gates registry's command definitions (GR #2978):
the crossing and the render leg, in the doc group's registry,
as siblings of the design database's routes."""
from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, flag, read_form, stand_down

root_arg = Arg(
    "root",
    help="Coordination root to look in (default: the working directory) — the root its gates.md stands at.",
)


def register_gatedb(registry: Registry) -> None:
    registry.register(
        Command(
            name="gates-cross",
            group="doc",
            help="The gates crossing: load a coordination root's gates.md into the coordination tables on the shared PostgreSQL (GAMERIGHT_COORDINATION_DSN, or the domain layer's DSN — the same shared server) — every gate a row with its legs and its dated events, the file's blocks carried whole beside the decomposed columns.",
            handler="gameright.doc.gatedb:gates_cross",
            args=(root_arg,),
            access="write",
            posture=stand_down(
                "The gates crossing",
                "its gate, leg, event and meta row writes",
            ),
        )
    )

    registry.register(
        Command(
            name="gates-render",
            group="doc",
            help="The gates render leg: write the coordination root's gates.md from the coordination tables (one direction — the database authors, the document renders). With --check, write nothing and fail if the standing file differs from the render.",
            handler="gameright.doc.gatedb:gates_render",
            args=(
                root_arg,
                Arg("check", kind="flag", help="Check only: report drift between the rows and the standing file; write nothing."),
            ),
            access=lambda a: not flag(a, "check"),
            posture=read_form(
                (("check", True),),
                "the drift check, nothing written",
                specimens=({}, {"check": True}),
            ),
        )
    )


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_gatedb
