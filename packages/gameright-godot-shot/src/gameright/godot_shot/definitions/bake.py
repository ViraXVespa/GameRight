from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, flag, read_form
from .capture import shot_root_arg


def register_bake(registry: Registry) -> None:
    registry.register(
        Command(
            name="bake",
            group="shot",
            help="Run declared bake steps (generalized from the demo's bake camp/ground/frames/soles): a JSON config declares each step's name, command or script, arguments, inputs and outputs. Lists steps, or runs one step, a group or all; fails when a declared output was not produced or a file outside the declared outputs changed.",
            handler="gameright.godot_shot.bake.cmd:bake_cmd",
            args=(
                shot_root_arg,
                Arg("step", kind="positional", optional=True, help="The step to run."),
                Arg("config", help="JSON config declaring the bake steps."),
                Arg("step-group", help="Run every step in this group, in declared order."),
                Arg("all", kind="flag", help="Run every declared step, in declared order."),
                Arg("list", kind="flag", help="List the declared steps and run nothing."),
            ),
            access=lambda a: not flag(a, "list"),
            posture=read_form((( "list", True),), "the step listing, nothing run", specimens=({}, {"list": True})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_bake
