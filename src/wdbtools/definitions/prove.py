"""The prove group's command definitions (the deps command is core's own).

One module per phase group, registered through the ``gameright.commands``
entry point (see the root pyproject) — core discovers and merges them
with every other installed provider; nothing here is imported by core."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: this package's checkout).",
)
godot_arg = Arg(
    "godot",
    help="Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).",
)

def register(registry: Registry) -> None:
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
            help="Check a tree's generated surfaces against the registry and its docs' gameright references against the command list.",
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

    register_about(registry, "prove")
