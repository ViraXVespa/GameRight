from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, stand_down
from gameright.core.definitions import register_about
from ..definitions_record import register_record
from .capture import shot_root_arg


def _register_record(registry: Registry) -> None:
    register_record(registry, shot_root_arg)


def _register_review(registry: Registry) -> None:
    registry.register(
        Command(
            name="review",
            group="shot",
            help="A second opinion on PNGs: stage them with a job file in a scratch folder and run an external reviewer program over them; its report.md verdict is the result.",
            handler="gameright.godot_shot.images:review",
            args=(
                Arg("pngs", kind="positional", many=True, help="PNG file(s) to review."),
                Arg("question", required=True, help="The question the reviewer must answer from the pictures."),
                Arg("rubric", help="Extra judging notes for the reviewer."),
                Arg("reviewer", help="Reviewer command; it runs in the staged folder and must write report.md there ({dir} = the folder). Without one the review fails in plain words — no verdict is invented."),
                Arg("zoom", many=True, help="Also stage an enlarged crop: N:X,Y,W,H (N = 1-based image number, box in the downsized shot)."),
                Arg("out", help="Scratch folder (default: <root>/_logs/shot-review/<timestamp>)."),
                Arg("timeout", type="int", default=900, help="Reviewer timeout in seconds (default 900)."),
                shot_root_arg,
            ),
            access="write",
            posture=stand_down("The shot review surface", "its review writes"),
        )
    )


def _register_about(registry: Registry) -> None:
    register_about(registry, "shot")

def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's own register functions, in the order the retired
    chain called them."""
    _register_record(registry)
    _register_review(registry)
    _register_about(registry)

