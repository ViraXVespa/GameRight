from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, stand_down


shot_root_arg = Arg(
    "root",
    help="Game repo tree to work on (default: the project tree the working directory is in).",
)


def _register_capture(registry: Registry) -> None:
    registry.register(
        Command(
            name="capture",
            group="shot",
            help="Capture a posed-camera postcard of one scene through the game's shot protocol.",
            handler="gameright.godot_shot.driver:capture",
            args=(
                shot_root_arg,
                Arg("scene", help="Scene to shoot: a name the tree declares in tools/data/scenes.json (default: the first declared scene; on a tree that declares none, any name, default dungeon). The name reaches the game's driver verbatim, unless the declaration gives the scene a flag."),
                Arg("seed", type="int", default=42, help="Dungeon seed (default 42)."),
                Arg("floor", type="int", default=1, help="Dungeon floor (default 1)."),
                Arg("zoom", help="Camera zoom (default 1.0)."),
                Arg("px", help="Player world X (default: spawn)."),
                Arg("pz", help="Player world Z (default: spawn)."),
                Arg("scale", type="int", default=100, help="PNG scale percent (default 100)."),
                Arg("width", type="int", default=0, help="Window width px (0 keeps the project size)."),
                Arg("height", type="int", default=0, help="Window height px (0 keeps the project size)."),
                Arg("settle-ms", type="int", default=1000, help="Milliseconds to settle before the capture (default 1000)."),
                Arg("hud", type="int", default=-1, help="1 = HUD on, 0 = off, -1 = the game's default."),
                Arg("show", type="int", default=0, help="1 = present the game in its window while shooting, 0 = hidden (default). A host that mounts the game in an uncontained viewport needs 1 for movie recording: Godot's movie maker records the root viewport, so a hidden game records black."),
                Arg("fixed-fps", type="int", default=0, help="Fixed engine frame delta, e.g. 60 (0 = real time)."),
                Arg("aim-line", kind="flag", help="Draw the player's aim line (default off in shots)."),
                Arg("no-pixels", kind="flag", help="Headless run: steps and asserts only, no PNGs."),
                Arg("steps", help="Shot flow JSON to run instead of a single postcard."),
                Arg("frames-dir", help="With --steps: where numbered frames go (default: the PNG's folder)."),
                Arg("out", help="PNG path (default: <log-dir>/<scene>-s<seed>-f<floor>.png)."),
                Arg("timeout", type="int", default=180, help="Godot timeout in seconds (default 180)."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, then PATH)."),
                Arg("log-dir", help="Run-log folder (default: <root>/_logs/shots)."),
            ),
            access="write",
            posture=stand_down("The shot capture surface", "its captures"),
        )
    )


def _register_flow(registry: Registry) -> None:
    registry.register(
        Command(
            name="flow",
            group="shot",
            help="Run one scripted shot flow: scripted input, shots, and asserts in one Godot boot.",
            handler="gameright.godot_shot.driver:flow",
            args=(
                Arg("flow", kind="positional", help="Flow name under tools/data/shot-flows/, or a flow JSON path."),
                shot_root_arg,
                Arg("no-pixels", kind="flag", help="Headless run: asserts only, no PNGs."),
                Arg("timeout", type="int", default=300, help="Godot timeout in seconds (default 300)."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, then PATH)."),
                Arg("log-dir", help="Run-log folder (default: <root>/_logs/shots)."),
            ),
            access="write",
            posture=stand_down("The shot flow surface", "its flow captures"),
        )
    )

def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's own register functions, in the order the retired
    chain called them."""
    _register_capture(registry)
    _register_flow(registry)

