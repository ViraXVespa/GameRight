"""Bench group: the perf-bench machinery (issue #1360).

The demo perf door's shared machinery, generalized into the
Godot toolset: a tree declares its bench subjects as data
(tools/data/bench.json — the declaration form), and these
commands run any declared subject the same way — the frame
form (a subject's own bench flag, desktop and web legs), the
advisory web form (declared flows, the baseline schema and
its comparison discipline), the desktop form (exported builds
driven from outside), the hitch sink's load and bars forms.
The environment contract (bench/env.py) names every record's
machine and conditions; records compare only within one
machine. The subjects and their baselines stay in the
consumer tree; nothing here certifies a product benchmark.
"""
from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, stand_down

BENCH = "gameright.godot.bench.commands"

COMMANDS = (
    Command(
        "frame", "bench",
        "Run one declared frame subject's own bench flag and reduce its hitch rows: "
        "the desktop leg (the game windowed on a fresh user dir) or the web leg (its "
        "declared export in a headed browser, the frame cap kept on). Judged by the "
        "report form and the 99% fps bar.",
        handler=f"{BENCH}:frame_command",
        access="write",
        posture=stand_down("The bench frame surface", "its run"),
        args=(
            Arg("subject", kind="positional", help="the declaration's frame subject name."),
            Arg("leg", default="desktop", choices=("desktop", "web"),
                help="desktop: the game itself. web: its declared web export."),
            Arg("decl", help="the bench declaration file, relative to the tree "
                             "(default tools/data/bench.json)."),
            Arg("godot", help="the Godot binary (default: $GODOT_BIN, PATH, the pinned install)."),
            Arg("site", help="web leg: an already-exported site folder instead of exporting."),
            Arg("root", help="the tree to read (default: the tree the working directory stands in)."),
        ),
    ),
    Command(
        "web", "bench",
        "The advisory web form: replay declared flows against a served export site, "
        "write the run's report JSON, and diff or save baselines under the threshold "
        "table. Advisory by default; a flow assert always fails, --strict fails a "
        "WORSE diff or a STUCK shot pair. An INVALID run never enters a baseline.",
        handler=f"{BENCH}:web_command",
        access="write",
        posture=stand_down("The bench web surface", "its run"),
        args=(
            Arg("flows", help="comma-separated flow names (default: every declared flow)."),
            Arg("site", help="the export site folder (default _out/web)."),
            Arg("decl", help="the bench declaration file, relative to the tree "
                             "(default tools/data/bench.json)."),
            Arg("save-baseline", help="merge this run's flows into this baseline file."),
            Arg("diff", help="diff this run against this baseline file."),
            Arg("max-worse-pct", type="float",
                help="override every metric's max-worse percent with one number."),
            Arg("repeat", type="int", default=1,
                help="run each flow N times and take the median run."),
            Arg("strict", kind="flag", help="fail on a WORSE diff or a STUCK shot pair."),
            Arg("release-ref", kind="flag",
                help="the release-reference mode: this run's baselines are release-mode "
                     "and never mix with debug ones."),
            Arg("mbps", type="float", help="throttle the network to this rate."),
            Arg("root", help="the tree to read (default: the tree the working directory stands in)."),
        ),
    ),
    Command(
        "desktop", "bench",
        "The desktop form: drive declared exported builds from outside the game "
        "under Xvfb, walking the declared phases with OS-level keys; per-phase mean "
        "and worst 1-second mspf from the engine's --print-fps, medians across "
        "runs, load seconds derived against the next phase's median. A comparison "
        "instrument, not a gate.",
        handler=f"{BENCH}:desktop_command",
        access="write",
        posture=stand_down("The bench desktop surface", "its run"),
        args=(
            Arg("builds", help="comma-separated build names (default: every declared build)."),
            Arg("runs", type="int", default=2, help="runs per build; the read is the median."),
            Arg("export", kind="flag", help="re-export each build before running it."),
            Arg("write-md", kind="flag", help="append the phase table to the declaration's record file."),
            Arg("decl", help="the bench declaration file, relative to the tree "
                             "(default tools/data/bench.json)."),
            Arg("godot", help="the Godot binary for --export."),
            Arg("root", help="the tree to read (default: the tree the working directory stands in)."),
        ),
    ),
    Command(
        "load", "bench",
        "The load form: run one declared timing leg's flag headless and read its "
        "LOAD: lines — total_ms, ok, and the per-mark times; the slowest marks are "
        "named. Fails on a timeout, a non-zero exit, script errors, or a missing "
        "total/ok.",
        handler=f"{BENCH}:load_command",
        access="write",
        posture=stand_down("The bench load surface", "its run"),
        args=(
            Arg("leg", kind="positional", help="the declaration's load leg name."),
            Arg("decl", help="the bench declaration file, relative to the tree "
                             "(default tools/data/bench.json)."),
            Arg("godot", help="the Godot binary (default: $GODOT_BIN, PATH, the pinned install)."),
            Arg("root", help="the tree to read (default: the tree the working directory stands in)."),
        ),
    ),
    Command(
        "bars", "bench",
        "The bars form: sample the web shell's landing bar and the game's loader "
        "bar against time, cold (throttled, cache empty) then cached on one "
        "profile; flags a 100% label over a short fill, a backwards fill, and a "
        "frozen gap over 0.6 s. The shell's element ids are the declaration's.",
        handler=f"{BENCH}:bars_command",
        access="write",
        posture=stand_down("The bench bars surface", "its run"),
        args=(
            Arg("site", help="the export site folder (default _out/web)."),
            Arg("mbps", type="float", default=3.0, help="the cold run's throttle rate."),
            Arg("decl", help="the bench declaration file, relative to the tree "
                             "(default tools/data/bench.json)."),
            Arg("root", help="the tree to read (default: the tree the working directory stands in)."),
        ),
    ),
)


def register(registry: Registry) -> None:
    for command in COMMANDS:
        registry.register(command)
