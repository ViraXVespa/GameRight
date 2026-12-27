"""The shot group's record-mode command definitions.

The registrations for the record handlers (``record``'s textsize,
movie, fullmap, tutorial and ``timeline``'s timeline mode) live
here, called from ``definitions.register``: definitions.py stands
at its recorded file-cap size, so the group's growth goes in a
sibling module along the record seam instead of growing the
frozen file (the ciworkflow extraction's shape, issue #361)."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, DRY, DRY_FORM, flag, read_form, stand_down, value


def register_record(registry: Registry, shot_root_arg: Arg) -> None:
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
            access=lambda a: bool(value(a, "out")) or not value(a, "from_dir"),
            posture=read_form(
        (("out", None),),
        "the measurement report, without the output image",
        what="The shot textsize surface",
        act="its capture", specimens=({"from_dir": "d", "out": "o"}, {"from_dir": "d"})),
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
            access=lambda a: not (flag(a, "list") or flag(a, "dry_run")),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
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
            access="write",
            posture=stand_down("The shot fullmap surface", "its map writes"),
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
            access=lambda a: flag(a, "run"),
            posture=read_form(
        (("run", False),), "the manifest check, without the capture", specimens=({"run": True}, {})),
        )
    )
    registry.register(
        Command(
            name="timeline",
            group="shot",
            help="Capture a deterministic timeline stage (tools/data/timelines.json): a frame-driven director with no shot-protocol handler, recorded with Godot's movie maker at a fixed fps and checked against its declared frame count and size, with a per-frame sha256 manifest.",
            handler="gameright.godot_shot.timeline:timeline",
            args=(
                Arg("name", help="Timeline name (omit, or pass --list, to list the catalog)."),
                shot_root_arg,
                Arg("list", kind="flag", help="List the catalog's timelines."),
                Arg("dry-run", kind="flag", help="Print the resolved entry and the Godot command line; record nothing."),
                Arg("frames-only", kind="flag", help="Keep the numbered frames as the product and skip the MP4 encode (the encode's deps are not needed)."),
                Arg("verify", kind="flag", help="Run the stage a second time and fail unless every frame is byte-identical to the first run (sha256 per frame) — the determinism proof."),
                Arg("out", help="MP4 path (default: <log-dir>/<name>/<name>.mp4)."),
                Arg("timeout", type="int", default=900, help="Godot timeout in seconds (default 900)."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, then PATH)."),
                Arg("log-dir", help="Run-log folder (default: <root>/_logs/timeline)."),
            ),
            access=lambda a: not (flag(a, "list") or flag(a, "dry_run")),
            posture=read_form(DRY, DRY_FORM, specimens=({}, {"dry_run": True})),
        )
    )
    registry.register(
        Command(
            name="campaign",
            group="shot",
            help="Run a capture campaign over many builds: per build a shot movie capture, a probe verification, and a checkpoint in a progress record; resumable, with verified builds skipped on the record.",
            handler="gameright.godot_shot.campaign:campaign",
            args=(
                Arg("file", kind="positional", help="Campaign JSON file: the build list, each build's capture recipe (in shot movie's vocabulary) and verify expectations."),
                Arg("state", help="Progress record path (default: <campaign>.progress.json beside the campaign file)."),
                Arg("only", help="Comma-separated build ids to run (default: every build in the campaign)."),
                Arg("force", kind="flag", help="Re-capture builds the record already marks verified."),
                Arg("godot", help="Godot binary for every build (overrides each recipe's own godot)."),
                Arg("dry-run", kind="flag", help="Print the queue with each build's recorded status; capture and write nothing."),
            ),
            access=lambda a: not flag(a, "dry_run"),
            posture=read_form(DRY, DRY_FORM, specimens=({"dry_run": False}, {"dry_run": True})),
        )
    )
    registry.register(
        Command(
            name="protocol-emit",
            group="shot",
            help="Write the generated shot-protocol artifact (the --gameright-shot-* flags and value shapes, flow keys, SHOT: mark formats, and error needles) at a path the consumer declares.",
            handler="gameright.godot_shot.protocolgen:protocol_emit",
            args=(
                Arg("dest", kind="positional", help="Path in the consumer tree where the artifact is written."),
            ),
            access="write",
            posture=stand_down(
        "The shot protocol-emit surface", "its protocol writes"
    ),
        )
    )
