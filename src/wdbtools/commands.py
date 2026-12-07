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
