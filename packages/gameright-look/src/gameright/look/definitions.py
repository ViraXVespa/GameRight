"""The look group's generic command definitions.

This package registers through the ``gameright.commands`` entry point
(see this package's pyproject) — core discovers and merges these
definitions with every other installed provider; nothing here is
imported by core. The look group is split across two providers:
this package carries the generic half (context, xref, func, route,
stat, changed, summary, output, and the group's ``about``), while the Godot
toolset's ``gameright.godot.definitions.look`` carries the Godot
third (scenes, facade, scripts) since step 5."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="context",
            group="look",
            help="Assemble a bounded context packet for an area, system, or keyword.",
            handler="gameright.look.context:context",
            args=(
                Arg(
                    "target",
                    kind="positional",
                    help="Area, system, or keyword to assemble context for.",
                ),
                Arg(
                    "root",
                    help="Tree to read routes, codemap, and docs from "
                    "(default: the project tree the working directory is in).",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="xref",
            group="look",
            help="Text search in a tree: a per-file index, or every hit when there are few.",
            handler="gameright.look.look:xref",
            args=(
                Arg("pattern", kind="positional", help="Text to find (case-insensitive)."),
                root_arg,
                Arg("path", help="One file or folder to search instead of the default source folders."),
                Arg("include", help="Filename glob to limit the search, e.g. *.gd (default: all files)."),
                Arg("regex", kind="flag", help="Treat the pattern as a regular expression."),
                Arg("expand", help="List every hit in this one file instead of the index."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="func",
            group="look",
            help="Show one GDScript or Python declaration, and nothing around it.",
            handler="gameright.look.look:func",
            args=(
                Arg("name", kind="positional", help="Declaration name to find."),
                root_arg,
                Arg("path", help="File to read the declaration from (default: search the tree for it)."),
                Arg("full", kind="flag", help="Print the whole declaration (default: first 20 lines)."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="route",
            group="look",
            help="Print one routes.yaml door or job card; with neither, list the doors.",
            handler="gameright.look.look:route",
            args=(
                root_arg,
                Arg("door", help="Door name (print its card)."),
                Arg("job", help="Job id, door.job (print its card)."),
                Arg("digest", kind="flag", help="With --door: one line per doc; with --job: that doc's headings with line numbers."),
                Arg("gates", kind="flag", help="Print the full gate triggers (default: gate names only)."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="stat",
            group="look",
            help="Bytes, lines, BOM, EOL and indent for a path — no file-body dump.",
            handler="gameright.look.look:stat",
            args=(
                Arg("target", kind="positional", help="File to stat, or a folder with --glob."),
                root_arg,
                Arg("glob", help="With a folder target: glob of files inside it to stat, e.g. *.gd."),
                Arg("max", type="int", default=40, help="Max files listed for a folder or glob (default 40)."),
            ),
            access="read",
            coverage_reason="gameright-look's test_look.py tests the stat reading directly (test_stat_reports_shape_without_a_body). The handler adapts argv to that reading.",
        )
    )
    registry.register(
        Command(
            name="changed",
            group="look",
            help="Git-changed paths with sizes; --since a commit, or --history to compare paths.",
            handler="gameright.look.look:changed",
            args=(
                root_arg,
                Arg("scope", help="Comma- or space-separated path prefixes to keep (default: everything)."),
                Arg("since", help="List committed paths that differ from this commit to HEAD instead of the worktree."),
                Arg("history", help="Comma- or space-separated paths: latest commits for each, and which changed last."),
                Arg("per-path", type="int", default=5, help="With --history: commits listed per path (default 5)."),
                Arg("head", kind="flag", help="Also print the HEAD sha and the recent log."),
                Arg("log-count", type="int", default=10, help="With --head: log lines shown (default 10)."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="summary",
            group="look",
            help="A job's last run in brief: verdict, failures, and tail from its run log.",
            handler="gameright.core.session:summary",
            args=(
                Arg("job", kind="positional", help="Job name: the folder under _logs/ to summarize."),
                root_arg,
                Arg("run", type="int", default=1, help="Which run to summarize: 1 = newest (default), 2 = the one before."),
                Arg("index", kind="flag", help="Print only the job's run index, not a run summary."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="output",
            group="look",
            help="Page or search a stored command body by its output handle (q17): the whole body an over-budget command stored under _logs/output-store. No handle lists the store's entries.",
            handler="gameright.core.outputstore:output",
            args=(
                Arg("handle", kind="positional", optional=True, help="The output handle to read (e.g. q17), as the omitting command's note named it. Omit to list the store's entries."),
                root_arg,
                Arg("start", type="int", default=1, help="First line of the page (default 1)."),
                Arg("count", type="int", default=50, help="Lines in the page (default 50)."),
                Arg("match", help="Serve only the lines containing this text, with their line numbers, instead of a page."),
            ),
            access="read",
        )
    )

    register_about(registry, "look")
