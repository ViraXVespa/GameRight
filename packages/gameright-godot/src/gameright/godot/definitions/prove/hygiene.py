from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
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
