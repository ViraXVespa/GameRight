"""Core's status command definitions, from ``status seat-span`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, STAND_DOWN, handler_wired, stand_down


def register_status_seat_span(registry: Registry) -> None:
    registry.register(
        Command(
            name="seat-span",
            group="status",
            help="Record one seat's cycle as phase spans (issue #1480): setup, survey, build, the Prove leg's two halves as separate figures (--prove-cheap the local gates, --prove-heavy-local a heavy suite run locally), CI wait, re-gates and landing, appended to the seat-span store (--store, the seat_spans: path, or seat-spans.d at the root). One record per seat: a seat that already stands refuses, first writing stands.",
            handler="gameright.core.statusseat:seat_span",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly, and the config is not loaded at all then.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its seat_spans: path wins over the top-level one.",
                ),
                Arg(
                    "store",
                    help="The seat-span store directory, named directly: overrides the configured seat_spans: path and the seat-spans.d default.",
                ),
                Arg(
                    "seat",
                    required=True,
                    help="The seat's own id, as it claimed and emitted under; it names the record's file, so a plain id (letters, digits, '.', '_' or '-').",
                ),
                Arg(
                    "repo",
                    required=True,
                    help="The repo the cycle carried (owner/name).",
                ),
                Arg(
                    "issue",
                    required=True,
                    help="The issue number the cycle carried.",
                ),
                Arg(
                    "size",
                    required=True,
                    choices=("small", "large"),
                    help="The build's size class: small (a form change, a toggle, a label cure — the class the acceptance's median is stated over) or large (an honestly big build).",
                ),
                Arg(
                    "date",
                    help="The landing's date, YYYY-MM-DD (default: today, UTC).",
                ),
                Arg(
                    "contention",
                    help="The pool state the cycle ran under, in the seat's own short words (the seats it shared the machine with, or that it ran alone).",
                ),
                Arg(
                    "setup",
                    type="int",
                    required=True,
                    help="Setup span, whole seconds: the tree, the worktree and the environment, ready to build.",
                ),
                Arg(
                    "survey",
                    type="int",
                    required=True,
                    help="Survey span, whole seconds: Gather and Understand — the reads the build stood on.",
                ),
                Arg(
                    "build",
                    type="int",
                    required=True,
                    help="Build span, whole seconds: Implement — the writing.",
                ),
                Arg(
                    "prove-cheap",
                    type="int",
                    required=True,
                    help="The Prove leg's cheap half, whole seconds: the local gates in the seat's own tree.",
                ),
                Arg(
                    "prove-heavy-local",
                    type="int",
                    required=True,
                    help="The Prove leg's heavy half run locally, whole seconds: a suite-scale run on this machine instead of the board — stated apart from the cheap half, never folded into it.",
                ),
                Arg(
                    "ci-wait",
                    type="int",
                    required=True,
                    help="CI wait, whole seconds: the heavy half on the board, PR open to settled.",
                ),
                Arg(
                    "regates",
                    type="int",
                    required=True,
                    help="How many times the seat re-gated against a moved main.",
                ),
                Arg(
                    "landing",
                    type="int",
                    required=True,
                    help="Landing span, whole seconds: the landing act itself — merge, release, receipt, pickup.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The seat-span surface", "its append to the seat-span store"
    ),
        )
    )
    registry.register(
        Command(
            name="seat-table",
            group="status",
            help="Render the seat-span store as the phase table (issue #1480): one row per recorded seat with its spans, and the medians under it — the whole store's, and the small builds' own against the acceptance's 30 minutes. A record the table cannot parse fails the read and names its file. Reads only.",
            handler="gameright.core.statusseattable:seat_table",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused for the store when --store names it directly, and the config is not loaded at all then.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its seat_spans: path wins over the top-level one.",
                ),
                Arg(
                    "store",
                    help="The seat-span store directory to render, named directly: overrides the configured seat_spans: path and the seat-spans.d default.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="pr-sweep",
            group="status",
            help="Sweep a repo's open PRs for the ones that cannot verify themselves: a non-draft head at zero judged runs past grace, or a head message carrying a CI-suppression directive, earns a block comment and the block label; a stalled conflicted or unverifiable head is named cure-ready; blocks lift on a settled-green head. Settings: .github/pr-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusprsweep:pr_sweep",
            args=(
                Arg(
                    "repo",
                    help="The repo to sweep, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sweep's settings stand in: .github/pr-sweep.yml under it (default: the working directory's tree). A tree without the file sweeps under the default settings.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Print what the sweep would do and change nothing: no comments, no labels.",
                ),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="mechanism-check",
            group="status",
            help="Gate the driver checkpoint's next steps on live mechanisms (R6): every mechanism a step names is resolved against its substrate. A mechanism-less step is a defect; a spent or absent reference is named; an unverifiable mechanism is unverified, never standing. Reads only.",
            handler="gameright.core.statusmechanism:mechanism_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml and the checkpoint it names (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool, its checkpoint path, and its mechanism substrates. An unconfigured name watches the default pool.",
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

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_seat_span
