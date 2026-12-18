"""The prove group's Godot command definitions.

The prove group is split across two providers: the generic half
(contracts, catalogs, load-graph, docs-size, selftests, the prove
umbrella, and the group's ``about``) is registered by the
``gameright-prove`` package through its own ``gameright.commands``
entry point, while this module registers the Godot half
(script-cap, the runtime gates, dupes, unused, extract, and the
gdtoolkit pair format / style) from the
Godot toolset, through this package's entry point (named ``prove-godot``
to leave ``prove`` to gameright-prove). The ``deps`` command is
core's own definition. Nothing here is imported by core."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)
godot_arg = Arg(
    "godot",
    help="Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).",
)

def register(registry: Registry) -> None:
    registry.register(
        Command(
            name="script-cap",
            group="prove",
            help="Check a Godot tree's scripts: duplicate .gd basenames, strays outside the code roots (design/routes.yaml code_roots; default scripts/ + tools/data/), and the size cap. The oversize and duplicate verdicts ratchet against a cap baseline (design/script-cap-baseline.json when it stands): recorded debt stands at exactly its recorded shape, new or grown debt fails, and a shrunk or resolved entry fails until the baseline is re-saved; strays are never baselined.",
            handler="gameright.godot.prove:script_cap_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=10000, help="Size cap in bytes; a script at or over it fails (default 10000)."),
                Arg("baseline", help="Cap baseline the verdict ratchets against (default design/script-cap-baseline.json when it stands; an empty value disables the ratchet)."),
                Arg("save-baseline", help="Write the current oversize scripts and duplicate basenames as a cap baseline JSON here (the whole standing debt; takes no --limit override)."),
                Arg("landing-with", help="With --save-baseline: derive the baseline at landing — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); the baseline is recomputed from this tree's measurements judged against the union of the two landings' recorded claims, so a sibling landing that moved the same baseline is an ordinary event, not a conflict."),
                Arg("allow-raise", help="With --save-baseline: authorise the re-save's upward moves (a raised entry, a new entry, a dupe at more paths) as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("baseline-base", help="Also judge the standing baseline against its version at this git ref: an entry that rose since the ref without a raise record standing on it fails the run."),
                Arg("change-base", help="Judge the change against the baseline as it stands at this git ref instead of the working file (issue #873): the working file is read only as claims — an upward claim applies where its raise records chain from the ref's value to the claimed value — new and grown debt against the ref's baseline fails, and stale is reported, never taxed, because it banks at landing. The change judgement joins no save, no --baseline-base and no --limit slice."),
            ),
        )
    )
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
        )
    )
    registry.register(
        Command(
            name="dupes",
            group="prove",
            help="Duplicate-code sweep (godot-qa kit): duplicate functions, repeated blocks and literal-blind repeats; --gate checks them against the tree's allow file.",
            handler="gameright.godot.prove:dupes_cmd",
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
            name="extract",
            group="prove",
            help="Judge one named extraction (the Refactorer's gated flow): a dupes cluster key plus a receiving owner, ruled on by the measured-duplication, do-not-merge and owner-floor gates. Read-only — it rules on the proposal and moves nothing.",
            handler="gameright.godot.prove:extract_cmd",
            args=(
                prove_root,
                Arg("key", help="The dupes cluster to judge, by the key `prove dupes --gate` prints."),
                Arg("owner", help="The existing file that receives the cluster's shared body."),
                Arg("new-module", help="A new module to create as the receiving owner instead of --owner (name exactly one of the two)."),
                Arg("limit", type="int", default=10000, help="The floor in bytes the receiving owner must stay under with the moved code inside it (default 10000, the script cap)."),
                Arg("lang", default="all", choices=("gd", "py", "all"), help="Which sources the dupes sweep reads the cluster from: gd, py or all (default all)."),
                Arg("min-lines", type="int", default=4, help="Min function body lines for exact/shape/near groups (default 4)."),
                Arg("min-block", type="int", default=8, help="Min consecutive repeated code lines for block clones (default 8)."),
                Arg("min-run", type="int", default=4, help="Min adjacent literal-only call repeats for a run (default 4)."),
                Arg("min-clone", type="int", default=6, help="Min consecutive loose lines for a clone (default 6)."),
                Arg("gate-score", type="int", default=12, help="Non-run rows at or above this score clear the near-identical bar (default 12)."),
            ),
        )
    )
    registry.register(
        Command(
            name="unused",
            group="prove",
            help="Dead-code sweep (godot-qa kit): unreachable files, funcs and vars by reference graph from the project's real roots (report only; nothing is deleted).",
            handler="gameright.godot.prove:unused_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=24, help="Max finding rows printed; the counts always cover all (default 24)."),
            ),
        )
    )
    registry.register(
        Command(
            name="format",
            group="prove",
            help="Format check (gdtoolkit): every .gd in the tree against gdformat's --check reading, findings reported under the output contract — read-only, nothing is reformatted, and there is no fixing form. gdformat is a declared external program of the godot toolset (see prove deps); without it the check reports the declared-not-installed state instead of checking.",
            handler="gameright.godot.prove:format_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=24, help="Max finding rows printed; the counts always cover all (default 24)."),
                Arg("timeout", type="int", default=120, help="Seconds allowed for the gdformat run (default 120)."),
            ),
        )
    )
    registry.register(
        Command(
            name="style",
            group="prove",
            help="Style lint (gdtoolkit): gdlint's findings over every .gd in the tree, each row carrying the file, line, rule and the program's words — read-only. gdlint is a declared external program of the godot toolset (see prove deps); without it the check reports the declared-not-installed state instead of checking.",
            handler="gameright.godot.prove:style_cmd",
            args=(
                prove_root,
                Arg("limit", type="int", default=24, help="Max finding rows printed; the counts always cover all (default 24)."),
                Arg("timeout", type="int", default=120, help="Seconds allowed for the gdlint run (default 120)."),
            ),
        )
    )
