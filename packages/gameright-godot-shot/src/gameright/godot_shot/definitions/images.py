from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, read_form, stand_down, value
from .capture import shot_root_arg


def _register_diff(registry: Registry) -> None:
    registry.register(
        Command(
            name="diff",
            group="shot",
            help="Before/after pixel diff of two PNGs, or two folders paired by file name.",
            handler="gameright.godot_shot.images:diff",
            args=(
                Arg("before", kind="positional", help="Before PNG, or a folder of PNGs."),
                Arg("after", kind="positional", help="After PNG, or a folder of PNGs."),
                Arg("tol", type="int", default=0, help="Per-channel delta that still counts as unchanged (default 0)."),
                Arg("max-ratio", help="Fail when a frame changes more than this fraction of pixels (e.g. 0.02)."),
                Arg("mask", help="Ignore rectangles in 1920x1080 reference pixels: X,Y,W,H separated by ';'."),
                Arg("out", help="Folder for diff PNGs (dimmed before, changed pixels red); none are written without it."),
            ),
            access=lambda a: bool(value(a, "out")),
            posture=read_form(
        (("out", None),), "the report, without the output image", specimens=({"out": "o.png"}, {})),
        )
    )


def _register_crop(registry: Registry) -> None:
    registry.register(
        Command(
            name="crop",
            group="shot",
            help="Crop one region of a PNG and enlarge it (nearest-neighbour).",
            handler="gameright.godot_shot.images:crop",
            args=(
                Arg("png", kind="positional", help="PNG to crop."),
                Arg("box", required=True, help="Region to crop: X,Y,W,H in pixels."),
                Arg("zoom", type="int", default=2, help="Whole-number enlargement (default 2, max 16)."),
                Arg("out", help="Output PNG (default: <name>.crop.png beside the source)."),
            ),
            access="write",
            posture=stand_down("The shot crop surface", "its image writes"),
        )
    )


def _register_inspect(registry: Registry) -> None:
    registry.register(
        Command(
            name="inspect",
            group="shot",
            help="Named image facts about one PNG: describe, blank, contrast.",
            handler="gameright.godot_shot.images:inspect",
            args=(
                Arg("png", kind="positional", help="PNG to inspect."),
                Arg("check", default="all", choices=("all", "describe", "blank", "contrast"),
                    help="Which facts to report (default all); a blank image fails."),
            ),
            access="read",
        )
    )


def _register_zoom(registry: Registry) -> None:
    registry.register(
        Command(
            name="zoom",
            group="shot",
            help="Enlarge regions of a shot, from its full-size original in full/ when one is kept; several regions become one labeled montage.",
            handler="gameright.godot_shot.images:zoom",
            args=(
                Arg("src", kind="positional", help="PNG to zoom (the downsized shot)."),
                Arg("box", many=True, help="Region X,Y,W,H (repeatable)."),
                Arg("center", many=True, help="Region centre X,Y (repeatable); --size gives its size."),
                Arg("size", default="64,64", help="Centre region size W,H (default 64,64)."),
                Arg("rect-norm", many=True, help="Region as normalized corners X0,Y0,X1,Y1 (repeatable)."),
                Arg("space", default="down", choices=("down", "full"), help="Which pixel space regions are in (default down = the viewed PNG)."),
                Arg("scale", type="int", default=4, help="Whole-number enlargement (default 4)."),
                Arg("grid", kind="flag", help="Draw a 1px grid line on every original pixel (needs --scale >= 4)."),
                Arg("out", help="Output PNG (default: <name>-zoom.png beside the source)."),
            ),
            access="write",
            posture=stand_down("The shot zoom surface", "its image writes"),
        )
    )


def _register_ocr(registry: Registry) -> None:
    registry.register(
        Command(
            name="ocr",
            group="shot",
            help="Read a PNG (or one box in it) with the local Tesseract and rate the read ok/weak/fail (confidence, x-height, contrast, optional expected text).",
            handler="gameright.godot_shot.images:ocr",
            args=(
                Arg("pngs", kind="positional", many=True, help="PNG file(s) to read."),
                Arg("box", help="Read only this region: X,Y,W,H in pixels."),
                Arg("expect", help="Expected text; the read is scored against it (word-list compare for phrases)."),
                Arg("psm", type="int", default=6, help="Tesseract page segmentation mode (default 6)."),
                Arg("min-conf", default="70", help="Fail when the mean word confidence is under this (default 70)."),
            ),
            access="read",
        )
    )


def _register_show(registry: Registry) -> None:
    registry.register(
        Command(
            name="show",
            group="shot",
            help="Stage picture sheets in one prove-view folder (one sheet per group) and open the first sheet.",
            handler="gameright.godot_shot.images:show",
            args=(
                Arg("items", kind="positional", many=True, help="PNG paths, each optionally =description; frames under a shot-flow/<flow>/ folder group by flow."),
                Arg("groups", many=True, help="A named group as NAME:PATH=desc;PATH=desc (repeatable)."),
                Arg("ask", default="ask", help="Folder name under _logs/prove-view/ (default ask)."),
                Arg("no-open", kind="flag", help="Stage only; do not open the first sheet."),
                shot_root_arg,
            ),
            access="write",
            posture=stand_down("The shot show surface", "its writes"),
        )
    )

def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's own register functions, in the order the retired
    chain called them."""
    _register_diff(registry)
    _register_crop(registry)
    _register_inspect(registry)
    _register_zoom(registry)
    _register_ocr(registry)
    _register_show(registry)

