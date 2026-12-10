"""The shot group's command definitions.

One module per phase group, registered through the ``gameright.commands``
entry point (see this package's pyproject) — core discovers and merges them
with every other installed provider; nothing here is imported by core."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

shot_root_arg = Arg(
    "root",
    help="Game repo tree to work on (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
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
        )
    )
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
        )
    )
    registry.register(
        Command(
            name="flows",
            group="shot",
            help="Survey the shot flows in a tree: one line per flow, no pictures taken.",
            handler="gameright.godot_shot.flows:flows",
            args=(shot_root_arg,),
        )
    )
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
        )
    )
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
        )
    )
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
        )
    )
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
        )
    )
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
        )
    )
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
        )
    )
    registry.register(
        Command(
            name="textsize",
            group="shot",
            help="On-screen text sizes per screen and viewport in CSS px, from tools/data/text-size.json; --gate fails on under-floor text in gated viewports.",
            handler="gameright.godot_shot.record:textsize",
            args=(
                shot_root_arg,
                Arg("flow", help="Flow names, comma-separated (default: the data file's list)."),
                Arg("viewport", help="Viewport names, comma-separated (default: gated ones with --gate, else all)."),
                Arg("gate", kind="flag", help="Fail when a gated viewport has under-floor text or over-limit cover."),
                Arg("min", help="Override the data file's min_css floor."),
                Arg("out", help="Run folder (default: <root>/_logs/textsize/run)."),
                Arg("from-dir", help="Read an existing run folder instead of capturing (--from)."),
                Arg("compare", help="Older run folder: print (was X) next to each screen's min."),
                Arg("timeout", type="int", default=300, help="Per-flow Godot timeout in seconds (default 300)."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, then PATH)."),
            ),
        )
    )
    registry.register(
        Command(
            name="movie",
            group="shot",
            help="Record a catalog movie (tools/data/movies.json): scenario setup plus an input timeline, cut between its marks into an MP4.",
            handler="gameright.godot_shot.record:movie",
            args=(
                Arg("name", help="Movie name (omit, or pass --list, to list the catalog)."),
                shot_root_arg,
                Arg("list", kind="flag", help="List the catalog's movies, scenarios, views and sets."),
                Arg("dry-run", kind="flag", help="Print the composed flow JSON; record nothing."),
                Arg("game", help="Game tree to record in (default: --root)."),
                Arg("out", help="MP4 path (default: <log-dir>/<name>/<name>.mp4)."),
                Arg("keep-raw", kind="flag", help="Keep the raw movie-maker frames."),
                Arg("show", type="int", default=-1, help="1 = present the game in its window while recording, 0 = hidden, -1 = the movie's own show value from the catalog, else hidden (default). Present it when the game's shot host mounts the game in an uncontained viewport: Godot's movie maker records the root viewport, so a hidden game records black frames."),
                Arg("lenient", kind="flag", help="Cut the clip even when the run's verdict fails, if the recording reached its end mark; the result stays FAIL and reports the failures it was cut over."),
                Arg("timeout", type="int", default=1800, help="Godot timeout in seconds (default 1800)."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, then PATH)."),
                Arg("log-dir", help="Run-log folder (default: <root>/_logs/movie)."),
            ),
        )
    )
    registry.register(
        Command(
            name="fullmap",
            group="shot",
            help="The whole dungeon floor in one PNG: the game's sweep op tiles the floor, this stitches the tiles and scores the seams.",
            handler="gameright.godot_shot.record:fullmap",
            args=(
                shot_root_arg,
                Arg("seed", type="int", default=42, help="Dungeon seed (default 42)."),
                Arg("floor", type="int", default=1, help="Dungeon floor (default 1)."),
                Arg("zoom", help="Camera zoom (default 1.0)."),
                Arg("max-px", type="int", default=8192, help="Longest side of the stitched map (0 = full size; default 8192)."),
                Arg("keep-tiles", kind="flag", help="Keep the sweep tiles folder after stitching."),
                Arg("out", help="PNG path (default: <log-dir>/fullmap-s<seed>-f<floor>.png)."),
                Arg("timeout", type="int", default=900, help="Godot timeout in seconds (default 900)."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, then PATH)."),
                Arg("log-dir", help="Run-log folder (default: <root>/_logs/shots)."),
            ),
        )
    )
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
        )
    )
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
        )
    )
    registry.register(
        Command(
            name="tutorial",
            group="shot",
            help="How-to-Play screenshots from tools/data/tutorial_shots.json: check the manifest, or --run to capture and stage every topic's frame.",
            handler="gameright.godot_shot.record:tutorial",
            args=(
                shot_root_arg,
                Arg("run", kind="flag", help="Capture each topic's flow and stage the frames (default: check the manifest only)."),
                Arg("out", help="Staging folder (default: <root>/_out/tutorial; never under assets/)."),
                Arg("timeout", type="int", default=600, help="Per-flow Godot timeout in seconds (default 600)."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, then PATH)."),
                Arg("log-dir", help="Run-log folder (default: <root>/_logs/shots)."),
            ),
        )
    )
    registry.register(
        Command(
            name="bake-check",
            group="shot",
            help="Committed bake PNGs vs the stamps in their light sources (the game crashes on a mismatch); the pairs are the tree's declaration in tools/data/bakes.json.",
            handler="gameright.godot_shot.flows:bake_check",
            args=(shot_root_arg,),
        )
    )

    register_about(registry, "shot")
