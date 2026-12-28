"""Core's status command definitions, from ``status issue-route`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, STAND_DOWN, handler_wired


def register_status_issue_route(registry: Registry) -> None:
    registry.register(
        Command(
            name="issue-route",
            group="status",
            help="Route a batch selected on the derived axes (--row, --door, --state, --desk, --needs) to a desk (--to-desk): the membership prints first, and only --execute posts the /route statement and moves the desk: label. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusissuesort:issue_route",
            args=(
                Arg(
                    "repo",
                    help="The repo to route on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree).",
                ),
                Arg(
                    "row",
                    help="Select on the derived row (a code-map row slug, e.g. smoke): the derivation record first, the row: cache label second.",
                ),
                Arg(
                    "door",
                    help="Select on a door (design/routes.yaml), by its exception or its systems join.",
                ),
                Arg(
                    "state",
                    help="Select on the derived state (the consolidated vocabulary: blocked, needs-design-decision, awaiting-verdict, waiting-external, claimed, audit, blind, buildable).",
                ),
                Arg(
                    "desk",
                    help="Select on the current desk: label.",
                ),
                Arg(
                    "needs",
                    help="Select on a needs: label (e.g. gpu).",
                ),
                Arg(
                    "to-desk",
                    help="The destination desk the batch is routed to. Required: a route's target is never guessed.",
                ),
                Arg(
                    "execute",
                    kind="flag",
                    help="Perform the route (default: dry run — membership printed, nothing posted).",
                ),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="closure-sweep",
            group="status",
            help="The close-time sweep for one issue (--repo owner/name, --issue N): open linked issues and PRs, un-ingested sets, un-presented cases, carved-out limits. Non-empty names the close a waiver. Reads only.",
            handler="gameright.core.statusclosure:closure_sweep",
            args=(
                Arg(
                    "repo",
                    help="The board the issue stands on (owner/name). Required: a sweep's target is never guessed from the configured pool.",
                ),
                Arg(
                    "issue",
                    type="int",
                    help="The issue number the sweep answers for.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="decisions-check",
            group="status",
            help="Verify the open-decisions register (--register PATH, or the decisions: path in design/status.yaml, or open-decisions.md): a Decided entry must carry its citation; an Open entry whose subject stands decided is stale. An unread register is unverified, never a pass. Reads only.",
            handler="gameright.core.statusdecisions:decisions_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in). Unused when --register names the register directly.",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its decisions: path wins over the top-level one. Unused when --register names the register directly.",
                ),
                Arg(
                    "register",
                    help="The open-decisions register to verify, named directly: overrides the configured decisions: path and the open-decisions.md default, and the config is not loaded at all.",
                ),
                Arg(
                    "issue",
                    many=True,
                    help="Answer for one proposed decision card instead of verifying the whole register: the issue it names, as owner/repo#N; repeatable, one verdict per card.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="gauges-check",
            group="status",
            help="Cross-check the watched repos' roadmap gauges: each repo's committed roadmap-badge.json against the packet's recomputed figures — a divergence is named with both figures, failing the run; an unreadable badge leaves the gauge UNMEASURED. Reads only.",
            handler="gameright.core.statusgauges:gauges_check",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its repo pool and read source. An unconfigured name watches the default pool.",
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
            name="lag-check",
            group="status",
            help="Read the lag stamps on the surfaces named with --surface PATH (repeatable): each carries a stamp line naming its last reconciliation, its basis, and its bound; the run names each surface fresh, stale, unstamped or malformed. Reads only.",
            handler="gameright.core.statusdecisions:lag_check",
            args=(
                Arg(
                    "surface",
                    many=True,
                    help="A hand-kept surface whose lag stamp the run reads; repeatable. A relative path stands on the working directory.",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="receipts-check",
            group="status",
            help="Check a receipts batch's coverage against its board: every merge on the named repo(s) in the window (--since to --until, read through gh) must appear in the batch (--batch PATH, or - for stdin) in the checkable form. An unread board leaves the run unverified, never complete. Reads only.",
            handler="gameright.core.statusreceipts:receipts_check",
            args=(
                Arg(
                    "repo",
                    many=True,
                    help="The board whose merges the batch must cover (owner/name); repeatable.",
                ),
                Arg(
                    "batch",
                    help="The receipts batch to check: a file path, or - to read the batch from stdin.",
                ),
                Arg(
                    "since",
                    help="The window's opening instant (ISO; a merge at exactly this instant is in the window). A desk's receipts cron passes its last successful send.",
                ),
                Arg(
                    "until",
                    help="The window's closing instant (ISO, inclusive; default: the run's instant).",
                ),
            ),
            access="read",
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_issue_route
