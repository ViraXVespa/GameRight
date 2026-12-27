from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, NO_SAVE, SAVE_FORM, read_form, value
from .script_cap import prove_root


godot_arg = Arg(
    "godot",
    help="Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).",
)


def _register_gates(registry: Registry) -> None:
    registry.register(
        Command(
            name="gd-load",
            group="prove",
            help="Load scripts inside the real Godot project (autoloads present): a parse or compile error fails.",
            handler="gameright.godot.gates:gd_load_cmd",
            args=(
                prove_root,
                Arg("files", help="Comma/space list of .gd paths to load (default: changed + untracked vs --base)."),
                Arg("all", kind="flag", help="Load every live .gd in the project (addons/ excluded)."),
                Arg("base", help="Git ref for the default changed set (default: HEAD)."),
                Arg("timeout", type="int", default=180, help="Seconds allowed per Godot run (default 180)."),
                godot_arg,
            ),
            access="read",
            coverage_reason="gameright-godot's test_gates_*.py files drive gd_load directly — good, broken, all-files, and changed cases (test_gd_load_good_and_broken, test_gd_load_all_and_changed). gd_load_cmd adapts argv to gd_load.",
        )
    )

    registry.register(
        Command(
            name="import",
            group="prove",
            help="Headless editor import of a Godot project, then a static load of every live script.",
            handler="gameright.godot.gates:import_cmd",
            args=(
                prove_root,
                Arg("timeout", type="int", default=180, help="Seconds allowed per Godot run (default 180)."),
                Arg("no-static", kind="flag", help="Skip the static load of every live script after the import."),
                godot_arg,
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="smoke",
            group="prove",
            help="Run a Godot project's smoke phases: one surface, --mode headless (bot/CI) or display (PC).",
            handler="gameright.godot.gates:smoke_cmd",
            args=(
                prove_root,
                Arg("phases", help="Phase numbers, comma list e.g. 1,2,6 (default: the routes.yaml smokes default)."),
                Arg("door", help="Select phases from this routes.yaml door's smokes mapping."),
                Arg("job", help="Select phases from this routes.yaml door.job's smokes mapping."),
                Arg("mode", default="headless", choices=("headless", "display"), help="headless: no display (bot/CI). display: real renderer (PC; xvfb-run when no display is live)."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per phase (default 120)."),
                godot_arg,
            ),
            access="read",
        )
    )

    registry.register(
        Command(
            name="warnscan",
            group="prove",
            help="Warning sweep: run a Godot project headless, parse warnings/errors into findings, diff against a baseline. The sweep's areas (import, boot) are selectable with --areas, listable with --list, repeatable with --repeat, and the findings write out as a document with --out-md.",
            handler="gameright.godot.gates:warnscan_cmd",
            args=(
                prove_root,
                Arg("baseline", help="Baseline JSON to diff against, per area: any NEW finding fails; FIXED findings are reported, never fail."),
                Arg("save-baseline", help="Write the current findings as a baseline JSON here. A scan that did not run every area keeps an existing baseline's rows for the areas it did not cover; it never erases them."),
                Arg("areas", help="Run only these areas, comma/space list (the scan's areas are import and boot; default: every area). Areas not run are not judged against a baseline."),
                Arg("list", kind="flag", help="List the scan's areas and what each one runs, then stop — nothing is run and no Godot binary is needed."),
                Arg("repeat", type="int", default=1, help="Run the sweep this many times and merge the findings (the flakiness pass; default 1). A finding seen in some sweeps only is reported intermittent; the merged set is what a baseline diff judges."),
                Arg("out-md", help="Also write the findings as a Markdown document at this path."),
                Arg("timeout", type="int", default=120, help="Seconds allowed per Godot run (default 120)."),
                godot_arg,
            ),
            access=lambda a: bool(value(a, "save_baseline")),
            posture=read_form(NO_SAVE, SAVE_FORM, specimens=({"save_baseline": "b.json"}, {})),
        )
    )

    registry.register(
        Command(
            name="build",
            group="prove",
            help="The one batch gate: import + script-cap + load-graph + gd-load over a Godot project, one verdict.",
            handler="gameright.godot.gates:build_cmd",
            args=(
                prove_root,
                Arg("timeout", type="int", default=180, help="Seconds allowed per Godot run (default 180)."),
                Arg("baseline", help="Also run warnscan against this baseline JSON."),
                godot_arg,
            ),
            access="read",
            coverage_reason="gameright-godot's test_gates_*.py files drive build_gate directly, including the relative-root case (test_build_relative_root_passes). build_cmd adapts argv to build_gate.",
        )
    )
