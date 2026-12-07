"""Built-in commands: the foundation's proof that dispatch works.

One trivial command per phase group — ``about`` — which describes its group
and lists the group's commands *from the registry*, so the listing the user
sees at runtime is the same data the MCP list and the catalog are generated
from. Real tools land here (or in per-area modules registered the same way)
as the rebuild proceeds; nothing in this file is a port of a demo tool.
"""
from __future__ import annotations

from .registry import Arg, Command, Registry


class Context:
    """What a handler receives: parsed args, the reporter, the registry."""

    def __init__(self, command: Command, args, out, registry: Registry) -> None:
        self.command = command
        self.args = args
        self.out = out
        self.registry = registry


def about(ctx: Context) -> tuple[str, dict]:
    """Describe this command's phase group and list its commands."""
    group_help = dict(ctx.registry.groups())[ctx.command.group]
    ctx.out.line(f"{ctx.command.group} — {group_help}")
    for cmd in ctx.registry.commands(ctx.command.group):
        line = f"  wdb {cmd.id:<18} {cmd.help}"
        if getattr(ctx.args, "verbose", False):
            line += f"  [{cmd.handler}]"
        ctx.out.line(line)
    return "INFO", {"group": ctx.command.group}


def register_all(registry: Registry) -> None:
    registry.register(
        Command(
            name="context",
            group="look",
            help="Assemble a bounded context packet for an area, system, or keyword.",
            handler="wdbtools.context:context",
            args=(
                Arg(
                    "target",
                    kind="positional",
                    help="Area, system, or keyword to assemble context for.",
                ),
                Arg(
                    "root",
                    help="Tree to read routes, codemap, and docs from "
                    "(default: this package's checkout).",
                ),
            ),
        )
    )
    root_arg = Arg(
        "root",
        help="Tree to look in (default: this package's checkout).",
    )
    registry.register(
        Command(
            name="xref",
            group="look",
            help="Text search in a tree: a per-file index, or every hit when there are few.",
            handler="wdbtools.look:xref",
            args=(
                Arg("pattern", kind="positional", help="Text to find (case-insensitive)."),
                root_arg,
                Arg("path", help="One file or folder to search instead of the default source folders."),
                Arg("include", help="Filename glob to limit the search, e.g. *.gd (default: all files)."),
                Arg("regex", kind="flag", help="Treat the pattern as a regular expression."),
                Arg("expand", help="List every hit in this one file instead of the index."),
            ),
        )
    )
    registry.register(
        Command(
            name="func",
            group="look",
            help="Show one GDScript or Python declaration, and nothing around it.",
            handler="wdbtools.look:func",
            args=(
                Arg("name", kind="positional", help="Declaration name to find."),
                root_arg,
                Arg("path", help="File to read the declaration from (default: search the tree for it)."),
                Arg("full", kind="flag", help="Print the whole declaration (default: first 20 lines)."),
            ),
        )
    )
    registry.register(
        Command(
            name="route",
            group="look",
            help="Print one routes.yaml door or job card; with neither, list the doors.",
            handler="wdbtools.look:route",
            args=(
                root_arg,
                Arg("door", help="Door name (print its card)."),
                Arg("job", help="Job id, door.job (print its card)."),
                Arg("digest", kind="flag", help="With --door: one line per doc; with --job: that doc's headings with line numbers."),
                Arg("gates", kind="flag", help="Print the full gate triggers (default: gate names only)."),
            ),
        )
    )
    registry.register(
        Command(
            name="scenes",
            group="look",
            help="List .tscn nodes and attached scripts without dumping scene files.",
            handler="wdbtools.look:scenes",
            args=(
                root_arg,
                Arg("path", help="Scene file or folder (default: scenes)."),
                Arg("max-nodes", type="int", default=200, help="Max nodes listed across all scenes (default 200)."),
            ),
        )
    )
    registry.register(
        Command(
            name="facade",
            group="look",
            help="List a facade script and its cluster-folder helpers, by size.",
            handler="wdbtools.look:facade",
            args=(
                Arg("target", kind="positional", help="Facade .gd path, or a cluster folder."),
                root_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="stat",
            group="look",
            help="Bytes, lines, BOM, EOL and indent for a path — no file-body dump.",
            handler="wdbtools.look:stat",
            args=(
                Arg("target", kind="positional", help="File to stat, or a folder with --glob."),
                root_arg,
                Arg("glob", help="With a folder target: glob of files inside it to stat, e.g. *.gd."),
                Arg("max", type="int", default=40, help="Max files listed for a folder or glob (default 40)."),
            ),
        )
    )
    registry.register(
        Command(
            name="scripts",
            group="look",
            help="Function inventory per .gd file: counts and the largest functions.",
            handler="wdbtools.look:scripts",
            args=(
                root_arg,
                Arg("path", help="One .gd file or folder (default: the live scripts/ and tools/data/ trees)."),
                Arg("top-funcs", type="int", default=6, help="Largest functions to list per file (default 6)."),
                Arg("names", kind="flag", help="Print function names only, no line ranges or sizes."),
                Arg("all-names", kind="flag", help="Every function name in source order (implies --names)."),
            ),
        )
    )
    registry.register(
        Command(
            name="changed",
            group="look",
            help="Git-changed paths with sizes; --since a commit, or --history to compare paths.",
            handler="wdbtools.look:changed",
            args=(
                root_arg,
                Arg("scope", help="Comma- or space-separated path prefixes to keep (default: everything)."),
                Arg("since", help="List committed paths that differ from this commit to HEAD instead of the worktree."),
                Arg("history", help="Comma- or space-separated paths: latest commits for each, and which changed last."),
                Arg("per-path", type="int", default=5, help="With --history: commits listed per path (default 5)."),
                Arg("head", kind="flag", help="Also print the HEAD sha and the recent log."),
            ),
        )
    )
    prove_root = Arg(
        "root",
        help="Tree to check (default: this package's checkout).",
    )
    registry.register(
        Command(
            name="contracts",
            group="prove",
            help="Check the command contract: every registered handler resolves and the CLI parser carries every command.",
            handler="wdbtools.prove:contracts",
            args=(),
        )
    )
    registry.register(
        Command(
            name="catalogs",
            group="prove",
            help="Check a tree's generated surfaces against the registry and its docs' wdb references against the command list.",
            handler="wdbtools.prove:catalogs",
            args=(prove_root,),
        )
    )
    registry.register(
        Command(
            name="script-cap",
            group="prove",
            help="Check a Godot tree's scripts: duplicate .gd basenames, strays outside scripts/, and the size cap.",
            handler="wdbtools.prove:script_cap_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=10000, help="Size cap in bytes; a script at or over it fails (default 10000)."),
            ),
        )
    )
    registry.register(
        Command(
            name="load-graph",
            group="prove",
            help="Check design/routes.yaml against the design docs: routed docs exist, design docs are routed.",
            handler="wdbtools.prove:load_graph_cmd",
            args=(prove_root,),
        )
    )
    registry.register(
        Command(
            name="docs-size",
            group="prove",
            help="Sweep a tree's docs by size: root, design/, docs/ and skill docs at or over the limit, largest first.",
            handler="wdbtools.prove:docs_size_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=8000, help="Size limit in bytes (default 8000)."),
                Arg("all", kind="flag", help="List every doc, not only those at or over the limit."),
            ),
        )
    )
    registry.register(
        Command(
            name="selftests",
            group="prove",
            help="Run a target repo's own selftests: its unittest suite and its --selftest scripts.",
            handler="wdbtools.prove:selftests",
            args=(
                prove_root,
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest (default 120)."),
            ),
        )
    )
    registry.register(
        Command(
            name="prove",
            group="prove",
            help="Diff-driven verification: pick the checks a change set needs, run them, one verdict.",
            handler="wdbtools.prove:prove",
            args=(
                prove_root,
                Arg("range", help="Git range to prove (e.g. origin/main...HEAD); default: the working tree."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest when selftests are selected (default 120)."),
                Arg("gates", kind="flag", help="Also run the Godot-runtime gate gd-load over the changed scripts."),
            ),
        )
    )
    godot_arg = Arg(
        "godot",
        help="Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).",
    )
    registry.register(
        Command(
            name="gd-load",
            group="prove",
            help="Load scripts inside the real Godot project (autoloads present): a parse or compile error fails.",
            handler="wdbtools.gates:gd_load_cmd",
            args=(
                prove_root,
                Arg("files", help="Comma/space list of .gd paths to load (default: changed + untracked vs --base)."),
                Arg("all", kind="flag", help="Load every live .gd in the project (addons/ excluded)."),
                Arg("base", help="Git ref for the default changed set (default: HEAD)."),
                Arg("timeout", type="int", default=180, help="Seconds allowed per Godot run (default 180)."),
                godot_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="import",
            group="prove",
            help="Headless editor import of a Godot project, then a static load of every live script.",
            handler="wdbtools.gates:import_cmd",
            args=(
                prove_root,
                Arg("timeout", type="int", default=180, help="Seconds allowed per Godot run (default 180)."),
                Arg("no-static", kind="flag", help="Skip the static load of every live script after the import."),
                godot_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="smoke",
            group="prove",
            help="Run a Godot project's smoke phases: one surface, --mode headless (bot/CI) or display (PC).",
            handler="wdbtools.gates:smoke_cmd",
            args=(
                prove_root,
                Arg("phases", help="Phase numbers, comma list e.g. 1,2,6 (default: the routes.yaml smokes default)."),
                Arg("door", help="Select phases from this routes.yaml door's smokes mapping."),
                Arg("job", help="Select phases from this routes.yaml door.job's smokes mapping."),
                Arg("mode", default="headless", choices=("headless", "display"), help="headless: no display (bot/CI). display: real renderer (PC; xvfb-run when no display is live)."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per phase (default 120)."),
                godot_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="warnscan",
            group="prove",
            help="Warning sweep: run a Godot project headless, parse warnings/errors into findings, diff against a baseline.",
            handler="wdbtools.gates:warnscan_cmd",
            args=(
                prove_root,
                Arg("baseline", help="Baseline JSON to diff against: any NEW finding fails."),
                Arg("save-baseline", help="Write the current findings as a baseline JSON here."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per Godot run (default 120)."),
                godot_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="build",
            group="prove",
            help="The one batch gate: import + script-cap + load-graph + gd-load over a Godot project, one verdict.",
            handler="wdbtools.gates:build_cmd",
            args=(
                prove_root,
                Arg("timeout", type="int", default=180, help="Seconds allowed per Godot run (default 180)."),
                Arg("baseline", help="Also run warnscan against this baseline JSON."),
                godot_arg,
            ),
        )
    )
    registry.register(
        Command(
            name="dupes",
            group="prove",
            help="Duplicate-code sweep (godot-qa kit): duplicate functions, repeated blocks and literal-blind repeats; --gate checks them against the tree's allow file.",
            handler="wdbtools.prove:dupes_cmd",
            args=(
                prove_root,
                Arg("lang", default="all", choices=("gd", "py", "all"), help="Which sources to scan: gd, py or all (default all)."),
                Arg("min-lines", type="int", default=4, help="Min function body lines for exact/shape/near groups (default 4)."),
                Arg("min-block", type="int", default=8, help="Min consecutive repeated code lines for block clones (default 8)."),
                Arg("min-run", type="int", default=4, help="Min adjacent literal-only call repeats for a run (default 4)."),
                Arg("min-clone", type="int", default=6, help="Min consecutive loose lines for a clone (default 6)."),
                Arg("gate", kind="flag", help="FAIL on a gated row not in the tree's dupes allow file (or a stale entry)."),
                Arg("gate-score", type="int", default=12, help="Non-run rows at or above this score are gated (default 12)."),
                Arg("top", type="int", default=40, help="Ranked rows printed after the summary (default 40)."),
            ),
        )
    )
    registry.register(
        Command(
            name="unused",
            group="prove",
            help="Dead-code sweep (godot-qa kit): unreachable files, funcs and vars by reference graph from the project's real roots (report only; nothing is deleted).",
            handler="wdbtools.prove:unused_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=24, help="Max finding rows printed; the counts always cover all (default 24)."),
            ),
        )
    )
    registry.register(
        Command(
            name="summary",
            group="look",
            help="A job's last run in brief: verdict, failures, and tail from its run log.",
            handler="wdbtools.session:summary",
            args=(
                Arg("job", kind="positional", help="Job name: the folder under _logs/ to summarize."),
                root_arg,
                Arg("run", type="int", default=1, help="Which run to summarize: 1 = newest (default), 2 = the one before."),
                Arg("index", kind="flag", help="Print only the job's run index, not a run summary."),
            ),
        )
    )
    shot_root_arg = Arg(
        "root",
        help="Game repo tree to work on (default: this package's checkout).",
    )
    registry.register(
        Command(
            name="capture",
            group="shot",
            help="Capture a posed-camera postcard of one scene through the game's shot protocol.",
            handler="wdbtools.shot:capture",
            args=(
                shot_root_arg,
                Arg("scene", default="dungeon", choices=("dungeon", "camp", "hub", "title", "splash", "fs_gate"), help="Scene to shoot (default dungeon)."),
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
            handler="wdbtools.shot:flow",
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
            handler="wdbtools.shot:flows",
            args=(shot_root_arg,),
        )
    )
    registry.register(
        Command(
            name="diff",
            group="shot",
            help="Before/after pixel diff of two PNGs, or two folders paired by file name.",
            handler="wdbtools.shot:diff",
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
            handler="wdbtools.shot:crop",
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
            handler="wdbtools.shot:inspect",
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
            handler="wdbtools.shot:gaps",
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
            handler="wdbtools.shot:zoom",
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
            handler="wdbtools.shot:ocr",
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
            handler="wdbtools.shot:textsize",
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
            handler="wdbtools.shot:movie",
            args=(
                Arg("name", help="Movie name (omit, or pass --list, to list the catalog)."),
                shot_root_arg,
                Arg("list", kind="flag", help="List the catalog's movies, scenarios, views and sets."),
                Arg("dry-run", kind="flag", help="Print the composed flow JSON; record nothing."),
                Arg("game", help="Game tree to record in (default: --root)."),
                Arg("out", help="MP4 path (default: <log-dir>/<name>/<name>.mp4)."),
                Arg("keep-raw", kind="flag", help="Keep the raw movie-maker frames."),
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
            handler="wdbtools.shot:fullmap",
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
            handler="wdbtools.shot:review",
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
            handler="wdbtools.shot:show",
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
            handler="wdbtools.shot:tutorial",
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
            help="Committed bake PNGs vs the stamps in their light sources (the game crashes on a mismatch).",
            handler="wdbtools.shot:bake_check",
            args=(shot_root_arg,),
        )
    )
    registry.register(
        Command(
            name="clip",
            group="media",
            help="ffmpeg clip edits: info, trim, crossfade join, caption, side-by-side, X/GIF export, crop, zoom, fit, wipe, pip, mark, plus the compose layer (ba, punch, callout, montage, spec).",
            handler="wdbtools.media_clip:clip",
            args=(
                Arg(
                    "op",
                    kind="positional",
                    help="What to do.",
                    choices=(
                        "info", "trim", "join", "caption", "sbs", "export",
                        "crop", "zoom", "fit", "wipe", "pip", "mark",
                        "ba", "punch", "callout", "montage", "spec",
                    ),
                ),
                Arg(
                    "inputs",
                    kind="positional",
                    many=True,
                    help="Input clip(s): one for most ops, two for sbs/wipe/pip/ba, two or more for join/montage; spec takes the JSON edit list.",
                ),
                Arg(
                    "root",
                    help="Tree the default output folder and tools/data/movies.json live in (default: this package's checkout).",
                ),
                Arg("out", help="Output path (default: <root>/_logs/clip/<op>.mp4)."),
                Arg("start", type="float", default=0.0, help="trim / caption / zoom start seconds."),
                Arg("end", type="float", default=0.0, help="trim / caption / zoom end seconds (0 = to the end)."),
                Arg("fade", type="float", default=0.5, help="join: crossfade seconds."),
                Arg("text", default="", help="caption text."),
                Arg("pos", default="bottom", choices=("top", "bottom"), help="caption position."),
                Arg(
                    "cue",
                    many=True,
                    help="caption: timed cue START,END,TEXT (repeatable; END 0 = to the end).",
                ),
                Arg("labels", default="Before,After", help="sbs/wipe: the two labels, comma separated."),
                Arg("font", default="", help="caption font file (default: fontconfig sans)."),
                Arg(
                    "kind",
                    default="x",
                    choices=("x", "gif", "portrait"),
                    help="export target (portrait: 720x1280 box fit, blurred fill unless --fill is set).",
                ),
                Arg("width", type="int", default=0, help="export width (x: max 1280; gif: default 640)."),
                Arg(
                    "box",
                    many=True,
                    help="crop/zoom/mark: X,Y,W,H in px or fractions, or a region name from tools/data/movies.json (repeatable for mark).",
                ),
                Arg("to", default="", help="zoom: end box (the view eases from --box to --to)."),
                Arg("movie", default="", help="Movie in tools/data/movies.json whose regions --box names."),
                Arg("size", default="", help="crop/zoom/fit/export: x, x-square, x-portrait or WxH."),
                Arg(
                    "fill",
                    default="pad",
                    choices=("pad", "crop", "blur", "track", "focus", "box"),
                    help="fit/export/montage: pad, crop, or blurred fill, or a portrait subject-tracking fill (track/focus crop to the callout regions, box needs --box).",
                ),
                Arg(
                    "transition",
                    default="fade",
                    help="join: xfade transition.",
                    choices=(
                        "fade", "dissolve", "fadeblack", "fadewhite", "wipeleft",
                        "wiperight", "wipeup", "wipedown", "slideleft", "slideright",
                        "slideup", "slidedown", "smoothleft", "smoothright",
                        "circleopen", "circleclose", "radial", "pixelize",
                    ),
                ),
                Arg("stack", default="h", choices=("h", "v"), help="sbs: h side by side, v before over after."),
                Arg("hold", type="float", default=0.6, help="wipe: seconds on before before the sweep."),
                Arg("sweep", type="float", default=1.6, help="wipe: seconds per sweep."),
                Arg("once", kind="flag", help="wipe: sweep once (no sweep back)."),
                Arg("corner", default="tr", choices=("tl", "tr", "bl", "br"), help="pip corner."),
                Arg("scale", type="float", default=0.33, help="pip inset width share."),
                Arg("color", default="#ffd23f", help="mark/callout colour."),
                Arg("no-arrows", kind="flag", help="mark: boxes only, no arrows."),
                Arg("shape", default="box", choices=("box", "ring"), help="callout outline shape."),
                Arg("leader", kind="flag", help="callout: chip offset with a leader line."),
                Arg("layout", default="auto", choices=("auto", "wipe", "sbs", "stack"), help="ba layout (auto: zoom + wipe for a small or subtle change, side by side for a big one)."),
                Arg("style", default="plain", choices=("plain", "promo"), help="wipe/ba: promo = chip labels, eased grip divider, one sweep."),
                Arg("subs", default="", help="wipe/ba --style promo: chip sublines, comma separated (e.g. Week 8,Week 9)."),
                Arg("end-card", default="", help="wipe/ba --style promo and montage: end card TITLE|SUBLINE after the comparison/montage."),
            ),
        )
    )
    registry.register(
        Command(
            name="sfx",
            group="media",
            help="Placeholder SFX wavs from a cue spec (sine/noise/mix/cat synth graphs).",
            handler="wdbtools.media_sfx:sfx",
            args=(
                root_arg,
                Arg("spec", default="tools/data/sfx-cues.json", help="Cue spec, relative to --root (default: tools/data/sfx-cues.json)."),
                Arg("only", help="Cue names to include, comma or space separated (default: all cues)."),
                Arg("prefix", default="", help="Only cues whose name starts with this, e.g. p2_."),
                Arg("out-dir", default="assets/audio", help="Where wavs are written, relative to --root (default: assets/audio)."),
                Arg("list", kind="flag", help="List the selected cue names and exit."),
                Arg("check", kind="flag", help="Render to memory and compare with the written wavs; write nothing."),
                Arg("dry-run", kind="flag", help="Report what would be written; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="key",
            group="img",
            help="Key one chroma plate to alpha with the imglib staged keyer (matte.key).",
            handler="wdbtools.img:key_cmd",
            args=(
                Arg("src", kind="positional", help="Plate picture to key (PNG/JPG)."),
                Arg("out", help="Output PNG (default: <src-stem>.keyed.png beside the source)."),
                Arg("band", type="int", help="Edge-band width in px (default: the keyer's size-based pick)."),
            ),
        )
    )
    registry.register(
        Command(
            name="remap",
            group="img",
            help="Repaint a generated chroma plate to exact #FF00FF (the demo's plate-remap).",
            handler="wdbtools.img:remap_cmd",
            args=(
                Arg("src", kind="positional", help="Plate picture to remap (PNG/JPG)."),
                Arg("out", help="Output PNG (default: <src-stem>.remap.png beside the source)."),
                Arg("wand", type="float", default=48.0, help="Extra RGB distance to the nearest plate colour that still counts as plate (default 48)."),
                Arg("tol", type="float", help="Lab distance to the nearest plate colour that counts as plate (default: the library's)."),
                Arg("edge", type="int", default=4, help="Inward radius in px to hunt bleed (default 4)."),
                Arg("mask", help="Also write a debug mask PNG (magenta=plate, orange=bleed) here."),
            ),
        )
    )
    registry.register(
        Command(
            name="matte",
            group="img",
            help="Inspect a keyed picture: alpha facts plus the plate-bleed halo check; bleed fails.",
            handler="wdbtools.img:matte_cmd",
            args=(
                Arg("png", kind="positional", help="Keyed PNG to inspect."),
            ),
        )
    )
    registry.register(
        Command(
            name="compare",
            group="img",
            help="Pixel diff of two images with the imglib metrics (score, changed share, regions).",
            handler="wdbtools.img:compare_cmd",
            args=(
                Arg("before", kind="positional", help="Before image."),
                Arg("after", kind="positional", help="After image."),
                Arg("tol", type="int", default=0, help="Per-channel delta that still counts as unchanged (default 0)."),
                Arg("max-ratio", type="float", help="Fail when the changed share of pixels exceeds this fraction (e.g. 0.02)."),
                Arg("heatmap", help="Also write a heatmap PNG of the differences here."),
            ),
        )
    )
    registry.register(
        Command(
            name="info",
            group="img",
            help="Describe one image: size, alpha, content box, palette (imglib look.describe).",
            handler="wdbtools.img:info_cmd",
            args=(
                Arg("png", kind="positional", help="Image to describe."),
                Arg("colors", type="int", default=6, help="Palette colours to list (default 6)."),
            ),
        )
    )
    ship_root_arg = Arg(
        "root",
        help="Game tree to work on (default: this package's checkout).",
    )
    registry.register(
        Command(
            name="hash",
            group="ship",
            help="Hash the game-affecting export inputs, so Pages can skip a Godot export when it matches.",
            handler="wdbtools.ship:hash_command",
            args=(
                ship_root_arg,
                Arg("out", help="Optional stamp file to write the hash into."),
            ),
        )
    )
    registry.register(
        Command(
            name="mips",
            group="ship",
            help="Enable texture mipmaps on the 3D world imports (assets/sprites, tiles, props, fx).",
            handler="wdbtools.ship:mips_command",
            args=(
                ship_root_arg,
                Arg("check", kind="flag", help="Report only: FAIL if any import is waiting on the flip."),
            ),
        )
    )
    registry.register(
        Command(
            name="export",
            group="ship",
            help="Export the Web build: mips, import, Godot export, and the postexport stamp.",
            handler="wdbtools.ship:export_command",
            args=(
                ship_root_arg,
                Arg("out", help="Export folder (default: <root>/_out/web; a relative path is taken from --root)."),
                Arg("godot", help="Godot executable (default: $GODOT_BIN, then `godot` on PATH)."),
                Arg("preset", default="Web", help="Export preset name (default: Web)."),
                Arg("debug", kind="flag", help="Export the 'Web Debug' preset instead; needs --out (a scratch folder)."),
                Arg("timeout", type="int", default=900, help="Per-step timeout in seconds (default 900)."),
            ),
        )
    )
    registry.register(
        Command(
            name="postexport",
            group="ship",
            help="Stamp a Godot Web export: build id from the binary, cache-busted shell, notes script, streamed music.",
            handler="wdbtools.ship:postexport_command",
            args=(
                Arg("target", kind="positional", help="The export folder to stamp (the one holding index.html)."),
                ship_root_arg,
                Arg("notes-only", kind="flag", help="Only ensure the notes script tag in index.html."),
                Arg(
                    "music",
                    help="Comma-separated streamed-music paths under --root "
                    "(default: assets/audio/music_dungeon.mp3, assets/audio/music_hub.wav).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="notes",
            group="ship",
            help="Publish the version/changelog JSON onto a Pages site as loose data files and a notes.js payload.",
            handler="wdbtools.ship:notes_command",
            args=(
                ship_root_arg,
                Arg("site", help="Site folder to write data/ into (default: <root>/site)."),
            ),
        )
    )
    registry.register(
        Command(
            name="prune",
            group="doc",
            help="Prune old run logs under _logs/ to a total-size budget. Dry-run unless --apply.",
            handler="wdbtools.prune:prune",
            args=(
                root_arg,
                Arg("max-mb", type="int", default=100, help="Total-size budget for _logs/ in MB (default 100)."),
                Arg("apply", kind="flag", help="Actually delete. Without it, prune only reports what it would delete."),
            ),
        )
    )
    registry.register(
        Command(
            name="changelog",
            group="doc",
            help="Changelog mechanics: check entries, derive the next version, assemble a release.",
            handler="wdbtools.changelog:changelog",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: check a change set, derive the next version, or assemble a release.",
                    choices=("check", "next", "assemble"),
                ),
                Arg(
                    "root",
                    help="Repo tree to work on (default: this package's checkout).",
                ),
                Arg(
                    "diff",
                    help="File holding `git diff --name-status` output for the change set (check only).",
                ),
                Arg(
                    "range",
                    help="Git range to diff for the change set, e.g. origin/main...HEAD (check only).",
                ),
                Arg(
                    "base-ref",
                    help="Git ref the change set is measured against; base entries and changelog are read from it (check only).",
                ),
                Arg(
                    "date",
                    help="Release date for the assembled heading, YYYY-MM-DD (assemble only; default: today).",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Preview the assembled release without writing anything (assemble only).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="patch",
            group="doc",
            help="Bounded, idempotent doc edits: replace, ensure-line, set-read-when, write, replace-file, apply.",
            handler="wdbtools.patch:patch",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="The edit to make.",
                    choices=("replace", "ensure-line", "set-read-when", "write", "replace-file", "apply"),
                ),
                root_arg,
                Arg("file", help="File to edit, relative to the root (replace/ensure-line/set-read-when/write/replace-file)."),
                Arg("old", help="Text to find, first occurrence (replace). A literal \\n stands for a newline."),
                Arg("old-file", help="File holding the text to find (replace, multi-line)."),
                Arg("new", help="Replacement text (replace). A literal \\n stands for a newline."),
                Arg("new-file", help="File holding the replacement text (replace, multi-line)."),
                Arg("line", help="The line to add if it is missing (ensure-line)."),
                Arg("after", help="Anchor text: insert after the first line containing it (ensure-line; default: end of file)."),
                Arg("value", help="New text after `Read when:` (set-read-when)."),
                Arg("text", help="File body (write/replace-file). A literal \\n stands for a newline."),
                Arg("text-file", help="File holding the body (write/replace-file)."),
                Arg("b64", help="Body as base64 instead of --text/--text-file (write/replace-file)."),
                Arg("plan", help="JSON plan file for apply: a list of ops, or an object with an \"ops\" list."),
                Arg("bom", kind="flag", help="Write a UTF-8 BOM (write; default: keep the file's own)."),
                Arg("append", kind="flag", help="Append the body instead of replacing the file (write)."),
                Arg("dry-run", kind="flag", help="Validate and report what would change; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="task",
            group="doc",
            help="Shared task files in design/tasks/: list, show, new, update, done, index, check.",
            handler="wdbtools.tasks:task",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do with the tree's task files.",
                    choices=("list", "show", "new", "update", "done", "index", "check"),
                ),
                root_arg,
                Arg("id", help="Task id (file name without .md): show/new/update/done."),
                Arg("owner", help="Task owner (new), or the owner to list (list).", choices=("build", "web", "bot")),
                Arg("title", help="One-line title (new)."),
                Arg("status", help="New status (update).", choices=("open", "active", "blocked")),
                Arg("needs", help="Comma-separated task ids this waits on (new/update; 'none' clears)."),
                Arg("done-when", help="The check that proves the task is finished (new)."),
                Arg("resume", help="How a fresh session picks the task up (new)."),
                Arg("section", help="Section title to replace, e.g. 'Open questions' (update; added when missing)."),
                Arg("body", help="Body markdown (new), or the section's new body (update with --section)."),
                Arg("body-file", help="File holding the body markdown (new/update)."),
                Arg("changelog", help="With done: a markdown file to append the '- Finished task ...' bullet to."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing (new/update/done/index)."),
            ),
        )
    )
    registry.register(
        Command(
            name="tunable",
            group="doc",
            help="The numbers layer in design/tunables*.md: get, set, add, list, diff single rows.",
            handler="wdbtools.tunables:tunable",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do with the tunables rows.",
                    choices=("get", "set", "add", "list", "diff"),
                ),
                root_arg,
                Arg("key", help="Tunable key or alias (get/set/add), or a key fragment to filter by (list)."),
                Arg("set", help="The new Live cell text (set), or the new row's Live cell (add)."),
                Arg("after", help="Existing key: the new row goes below its row (add)."),
                Arg("system", help="Read only this system's file (default: all four tunables files).", choices=("main", "combat", "world", "economy")),
                Arg("verbose", kind="flag", help="With get: every matching row with all its fields."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing (set/add)."),
            ),
        )
    )
    registry.register(
        Command(
            name="code-map",
            group="doc",
            help="The design/code-map.md table: check coverage, print a row, patch a row, sweep a system.",
            handler="wdbtools.codemap:code_map",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: diff live scripts against the map (check), print one row (row), patch one row (patch), or print a coverage checklist (sweep).",
                    choices=("check", "row", "patch", "sweep"),
                ),
                root_arg,
                Arg("path", help="Row only: a script path or a system name to print the row for."),
                Arg("system", help="Patch/sweep: the system row name (exact, else unique prefix or substring)."),
                Arg("add", help="Patch: comma-separated live paths to add to the row (the demo's repeatable --add, respelled)."),
                Arg("remove", help="Patch: comma-separated listed paths to remove from the row."),
                Arg("rename", help="Patch: comma-separated old=new path renames within the row."),
                Arg("dry-run", kind="flag", help="Patch: print what would change; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="deps",
            group="prove",
            help="Check this machine against deps.toml: every external dep the tools need, found or missing.",
            handler="wdbtools.deps:deps",
            args=(),
        )
    )
    lint_root_arg = Arg(
        "root",
        help="Tree to work in (default: the target file's project, found by walking up to project.godot).",
    )
    registry.register(
        Command(
            name="split",
            group="lint",
            help="Split a GDScript into a facade plus cluster-folder helpers (a plan names what moves).",
            handler="wdbtools.lint:split",
            args=(
                Arg("file", kind="positional", help="The .gd file to split, relative to the root."),
                lint_root_arg,
                Arg("plan", help="JSON plan file: {\"<facade stem>_<rest>\": [func/const/var names to move]}. Without it, the file's items are listed."),
                Arg("list", kind="flag", help="List the file's items with sizes, calls and outside callers; write nothing."),
                Arg("in-folder", kind="flag", help="The file is a helper in a facade-less cluster folder: new helpers go beside it."),
                Arg("dry-run", kind="flag", help="Run the full checks and report what would be written; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="move",
            group="lint",
            help="Move or rename a facade cluster (git mv) and rewrite every reference to it.",
            handler="wdbtools.lint:move",
            args=(
                lint_root_arg,
                Arg("stem", help="Facade stem to move (with --from-dir / --to-dir)."),
                Arg("from-dir", help="Folder the cluster lives in now."),
                Arg("to-dir", help="Folder to move the cluster (or --files) to."),
                Arg("files", many=True, help="One file to move (repeat per file); with --to-dir."),
                Arg("plan", help="JSON plan file: {to_dir: [facade/helper .gd paths]} for a batch (one rewrite pass)."),
                Arg("map", help="JSON map file: {old_file: new_file} exact moves/renames; .uid sidecars follow."),
                Arg("list-cluster", help="Print the facade + cluster-folder helpers for this facade path and exit."),
                Arg("wrapper", kind="flag", help="Leave a one-line wrapper script at each old .gd path."),
                Arg("no-git", kind="flag", help="Use plain renames instead of git mv."),
                Arg("dry-run", kind="flag", help="Run the full checks (including the residual scan) and report; move nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="requal",
            group="lint",
            help="Qualify names that moved to helper modules: bare uses become Mod.name.",
            handler="wdbtools.lint:requal",
            args=(
                Arg("file", kind="positional", help="The .gd file to rewrite, relative to the root."),
                lint_root_arg,
                Arg("sym", many=True, help="NAME=Mod or NAME()=Mod (calls only): qualify NAME as Mod.NAME (repeatable; skips the auto lookup)."),
                Arg("check", kind="flag", help="Report unqualified moved names and callers of removed names; edit nothing."),
                Arg("all", kind="flag", help="Also rewrite matches inside comments and strings (default: list them, left as is)."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing."),
            ),
        )
    )
    registry.register(
        Command(
            name="blanks",
            group="lint",
            help="Collapse consecutive blank lines to one (BOM and line endings kept; strings and fences are content).",
            handler="wdbtools.lint:blanks",
            args=(
                lint_root_arg,
                Arg("path", many=True, help="File or folder to normalize (repeatable; default: the whole tree)."),
                Arg("ext", default="md,py,gd", help="Comma-separated suffixes to include (default md,py,gd)."),
                Arg("dry-run", kind="flag", help="Report what would change; write nothing."),
            ),
        )
    )
    for group, _purpose in registry.groups():
        args = ()
        if group == "look":
            # One flag, so the definition system has an argument to carry
            # through the CLI parser and both generated surfaces.
            args = (Arg("verbose", kind="flag", help="Also show each command's handler path."),)
        registry.register(
            Command(
                name="about",
                group=group,
                help=f"Describe the {group} phase group and list its commands.",
                handler="wdbtools.commands:about",
                args=args,
            )
        )
