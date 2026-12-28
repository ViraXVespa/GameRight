from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .capture import shot_root_arg


def _register_flows(registry: Registry) -> None:
    registry.register(
        Command(
            name="flows",
            group="shot",
            help="Survey the shot flows in a tree: one line per flow, no pictures taken.",
            handler="gameright.godot_shot.flows:flows",
            args=(shot_root_arg,),
            access="read",
        )
    )


def _register_gaps(registry: Registry) -> None:
    registry.register(
        Command(
            name="gaps",
            group="shot",
            help="UI states with no shot flow, and flow problems, from a tree's states.json.",
            handler="gameright.godot_shot.flows:gaps",
            args=(
                shot_root_arg,
                Arg("strict", kind="flag", help="Fail on uncovered states too (default: gaps are INFO)."),
                Arg("changed", help="Also list states that are new since this git ref (e.g. origin/main); an uncovered new state fails."),
                Arg("advisory", kind="flag", help="Report failures as INFO instead of failing."),
            ),
            access="read",
        )
    )


def _register_bake_check(registry: Registry) -> None:
    registry.register(
        Command(
            name="bake-check",
            group="shot",
            help="Committed bake PNGs vs the stamps in their light sources (the game crashes on a mismatch); the pairs are the tree's declaration in tools/data/bakes.json.",
            handler="gameright.godot_shot.flows:bake_check",
            args=(shot_root_arg,),
            access="read",
        )
    )

def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's own register functions, in the order the retired
    chain called them."""
    _register_flows(registry)
    _register_gaps(registry)
    _register_bake_check(registry)

