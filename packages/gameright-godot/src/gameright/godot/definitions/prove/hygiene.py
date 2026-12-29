from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, read_form, value
from .script_cap import prove_root


def _register_hygiene(registry: Registry) -> None:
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
            access="read",
        )
    )

    registry.register(
        Command(
            name="extract",
            group="prove",
            help="Judge one named extraction (the Maintenance's gated flow): a dupes cluster key plus a receiving owner, ruled on by the measured-duplication, do-not-merge and owner-floor gates. Read-only — it rules on the proposal and moves nothing.",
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
            access="read",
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
                Arg("paths", many=True, help="Chunk globs (repeat, or comma separated): print only the rows inside the chunk, GDScript and Python, and save the chunk view to _logs/unused-funcs/unused-chunk.json."),
                Arg("baseline", help="With --paths: diff the chunk's counts and rows against a chunk view saved earlier (an unused-chunk.json)."),
                Arg("plan-out", help="With --paths and --chunk N: write or replace the chunk's marked plan block in this file."),
                Arg("chunk", help="Chunk number or label for the plan block markers."),
            ),
            access=lambda a: bool(value(a, "plan_out")),
            posture=read_form((( "plan_out", None),), "the chunk view, no plan block written", specimens=({"plan_out": "plan.md"}, {})),
        )
    )


def register_chunk_finish(registry: Registry) -> None:
    registry.register(
        Command(
            name="chunk-finish",
            group="prove",
            help="Finish an unused-sweep chunk (restored from the demo's check chunk-finish): run the unused sweep, plus script-cap, gd-load, file-cap and code-map check when the changed set needs them, and prove unless --no-prove; a failing phase reruns once. GDScript and Python. Never commits.",
            handler="gameright.godot.prove.chunkfinish:chunk_finish_cmd",
            args=(
                prove_root,
                Arg("paths", many=True, help="Chunk globs passed to the unused sweep's chunk view."),
                Arg("baseline", help="With --paths: chunk view saved earlier, passed to the sweep."),
                Arg("plan-out", help="With --paths and --chunk N: when every phase is green, write the chunk's plan block there."),
                Arg("chunk", help="Chunk number or label for the plan block."),
                Arg("base", help="Diff base for the changed set (default: origin/main, else main, else HEAD)."),
                Arg("no-prove", kind="flag", help="Skip prove (quick loop; the final finish includes it)."),
            ),
            access=lambda a: bool(value(a, "plan_out")),
            posture=read_form((( "plan_out", None),), "the chunk finish phases, no plan block written", specimens=({"plan_out": "plan.md"}, {})),
        )
    )


def register_release(registry: Registry) -> None:
    registry.register(
        Command(
            name="release",
            group="prove",
            help="Release-mode proof (restored from the demo's gate release): on a scratch copy of the tree, optionally export the configured release preset, launch Godot with the configured drive script and extra arguments, and pass only when the run exits 0, prints the expected marker and shows no script error. The caller's tree is never edited. Without Godot or config it fails plainly.",
            handler="gameright.godot.release.cmd:release_cmd",
            args=(
                prove_root,
                Arg("config", help="JSON config: preset, drive, args, marker, timeout."),
                Arg("godot", help="Godot binary (default: $GODOT_BIN, PATH, or the pinned install)."),
            ),
            access="read",
        )
    )

def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's own register functions, in the order the retired
    chain called them."""
    _register_hygiene(registry)
    register_chunk_finish(registry)
    register_release(registry)

