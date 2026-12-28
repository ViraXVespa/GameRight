"""Core's status command definitions, from ``status scripture-check`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_status_scripture_check(registry: Registry) -> None:
    registry.register(
        Command(
            name="scripture-check",
            group="status",
            help="Verify the ruling records' quoted spans against their cited sources: a span the source does not carry, a span standing in a longer sentence, or a record with no cited span. An unread surface is unverified, never a pass. Reads only.",
            handler="gameright.core.statusscripture:scripture_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --surface names the surfaces directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: and decisions: paths win over the top-level ones. Unused when --surface names the surfaces directly.",
                ),
                Arg(
                    "surface",
                    many=True,
                    help="A ruling-record surface to verify, named directly: repeatable, and the config is not loaded at all. Without it, the surfaces are the gates registry, the decisions register, and MEMORY.md at the home directory.",
                ),
                Arg(
                    "sources",
                    many=True,
                    help="A directory cited sources resolve against, after the citing surface's own directory and before the home directory; repeatable.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="signal",
            group="status",
            help="The go-signal for gated work, or its refusal: every gate naming the work (--work) must stand RELEASED with its releasing event cited, or carry a cited Override — a WAITING or PARKED gate refuses, as does a defective registry. Reads only.",
            handler="gameright.core.statussignal:signal",
            args=(
                Arg(
                    "kind",
                    help="The signal's kind: settled-build, release, shoot, send, or publish — the go-signals the registry's header names.",
                ),
                Arg(
                    "work",
                    help="The work the signal releases, named as the registry's entries name it: matched against every gate's title and held work.",
                ),
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --registry names the registry directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its gates: path and signal: mode win over the top-level ones. Unused when --registry names the registry directly.",
                ),
                Arg(
                    "registry",
                    help="The approval-gates registry to consult, named directly: overrides the configured gates: path and the gates.md default, and the config is not loaded at all.",
                ),
                Arg(
                    "mode",
                    help="The gate's mode for this run: shadow (advise, pass either way) or binding (the printed text is the signal; a refusal fails). Wins over the configured signal: mode; undeclared everywhere, the run is shadow.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="rows-check",
            group="status",
            help="Compare every open issue's row: label with its derivation record's row, on every watched board, naming each mismatch — disagreement, record without label, label without record, second label, undeclared row. An unread board is unverified, never clean. Reads only.",
            handler="gameright.core.statusrows:rows_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool. An unconfigured name watches the default pool.",
                ),
                Arg(
                    "repo",
                    many=True,
                    help="Watch this repo (owner/name) instead of the configured pool; repeatable.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="landing-check",
            group="status",
            help="Run the tree's checks before a PR opens: PASS, or MISS with the fix verbatim. The set is the tree's declaration (--config, the landing: path, or design/landing.yaml); what cannot run is named unrunnable, never skipped. --issue adds the roadmap-coverage warning.",
            handler="gameright.core.statuslanding:landing_check",
            args=(
                Arg(
                    "root",
                    help="The tree the declared checks run in: holds design/status.yaml (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its landing: path wins over the top-level one. Unused when --config names the declaration directly.",
                ),
                Arg(
                    "config",
                    help="The landing declaration to run, named directly: overrides the configured landing: path and the design/landing.yaml default, and the status config is not loaded at all.",
                ),
                Arg(
                    "issue",
                    type="int",
                    help="The issue this build lands: the gate also reads the tree's roadmap (design/roadmap.yaml) for the issue's coverage and prints a warning — never a miss — when no roadmap item cites it, or when the citing item's stored status is planned over a build that exists. Without it, no issue read runs and the verdict is unchanged.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The landing-check surface",
        "its execution of the tree's declared checks",
    ),
        )
    )
    registry.register(
        Command(
            name="orient",
            group="status",
            help="Serve the tree's orientation bundle — version, landing checks, prove rules, rulings — each from its declared source. An undeclared source is a named absence, an unreadable one fails the run, a tree declaring none refused. --json prints it. Reads only.",
            handler="gameright.core.statusorient:orient",
            args=(
                Arg(
                    "root",
                    help="The tree to orient by (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its landing: path wins over the top-level one. Unused when --config names the declaration directly.",
                ),
                Arg(
                    "config",
                    help="The landing declaration to read, named directly: overrides the configured landing: path and the design/landing.yaml default, and the status config is not loaded at all.",
                ),
                Arg(
                    "path",
                    many=True,
                    help="A file the work touches, tree-relative: the rulings section serves the standing rulings governing the named paths and surfaces, ranked most specific first. Repeatable. With neither --path nor --surface, it serves the whole tree's governing set.",
                ),
                Arg(
                    "surface",
                    many=True,
                    help="A surface the work touches, as the rulings record states it: issue:<n>, command:<words> or skill:<name>. Repeatable; joins --path in scoping the rulings section.",
                ),
                Arg(
                    "json",
                    kind="flag",
                    help="Print the bundle as JSON instead of the prose rendering — the machine form a packet assembly embeds.",
                ),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_scripture_check
