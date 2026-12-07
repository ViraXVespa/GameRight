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
    ship_root_arg = Arg(
        "root",
        help="Game tree to work on (default: this package's checkout).",
    )
    registry.register(
        Command(
            name="graphs",
            group="ship",
            help="Generate the published code graphs: game group map, tools route map, and their data bundles.",
            handler="wdbtools.ship:graphs",
            args=(
                ship_root_arg,
                Arg(
                    "out",
                    help="Output folder for the bundle (default: <root>/_out/graphs; "
                    "a relative path is taken from --root).",
                ),
            ),
        )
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
