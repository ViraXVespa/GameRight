"""The look group's Godot command definitions.

The look group is split across two providers: the generic half
(context, xref, func, route, stat, changed, summary, and the
group's ``about``) is registered by the ``gameright-look`` package
through its own ``gameright.commands`` entry point, while this
module registers the Godot third (scenes, facade, scripts) from
the Godot toolset, through this package's entry point (named
``look-godot`` to leave ``look`` to gameright-look). Nothing here
is imported by core."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

root_arg = Arg(
    "root",
    help="Tree to look in (default: the project tree the working directory is in).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="scenes",
            group="look",
            help="List .tscn nodes and attached scripts without dumping scene files.",
            handler="gameright.godot.look:scenes",
            args=(
                root_arg,
                Arg("path", help="Scene file or folder (default: scenes)."),
                Arg("max-nodes", type="int", default=200, help="Max nodes listed across all scenes (default 200)."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="facade",
            group="look",
            help="List a facade script and its cluster-folder helpers, by size.",
            handler="gameright.godot.look:facade",
            args=(
                Arg("target", kind="positional", help="Facade .gd path, or a cluster folder."),
                root_arg,
            ),
            access="read",
            coverage_reason="gameright-godot's test_look.py tests the facade survey directly (test_facade_cluster_collects_folder_and_loose_helpers and the scenes/inventory tests around it). The handler adapts argv to that survey.",
        )
    )
    registry.register(
        Command(
            name="scripts",
            group="look",
            help="Function inventory per .gd file: counts and the largest functions.",
            handler="gameright.godot.look:scripts",
            args=(
                root_arg,
                Arg("path", help="One .gd file or folder (default: the live scripts/ and tools/data/ trees)."),
                Arg("top-funcs", type="int", default=6, help="Largest functions to list per file (default 6)."),
                Arg("names", kind="flag", help="Print function names only, no line ranges or sizes."),
                Arg("all-names", kind="flag", help="Every function name in source order (implies --names)."),
            ),
            access="read",
            coverage_reason="gameright-godot's test_look.py tests the scripts inventory directly (test_inventory_lists_funcs_largest_first, test_gd_funcs_sizes). The handler adapts argv to that inventory.",
        )
    )
