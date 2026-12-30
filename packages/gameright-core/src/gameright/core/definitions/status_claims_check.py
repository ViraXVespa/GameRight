"""Core's status command definitions, from ``status claims-check`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, STAND_DOWN, handler_wired


def register_status_claims_check(registry: Registry) -> None:
    registry.register(
        Command(
            name="claims-check",
            group="status",
            help="Read the claims ledger across the watched repos: every §3 claim parsed in the §3 grammar, its liveness computed over 2 hours. The default serve is the flagged form: the live claims as per-repo counts, with every collision, lapsed, released, malformed and unrecorded claim named in full; --all serves the whole ledger, one line per claim. A lapsed claim is flagged, never a failure; a malformed claim is named with its defect. Reads only.",
            handler="gameright.core.statusclaims:claims_check",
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
                Arg(
                    "all",
                    kind="flag",
                    help="Serve the whole ledger — one line per claim, every state — instead of the default flagged form: the live claims as per-repo counts and the flagged set in full (issue #2724).",
                ),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="claim",
            group="status",
            help="The §3 claims protocol's acting half, on one issue (--repo owner/name, --issue N, --agent NAME): post the /claim grammar block and apply the board's claimed label in the same act. Another agent's live claim refuses, naming the holder; an off board (claims_mode) refuses, naming the mode. --release posts the /release block instead. Writes to the board.",
            handler="gameright.core.statusclaim:claim",
            args=(
                Arg(
                    "root",
                    help="The watching tree: holds design/status.yaml, whose claims_mode for the target repo the act reads (default: the project tree the working directory is in).",
                ),
                Arg(
                    "requester",
                    help="Who is asking (default: 'default'): selects that requester's saved profile in design/status.yaml — its claims_mode layering decides the target repo's mode.",
                ),
                Arg(
                    "repo",
                    help="The board the act lands on (owner/name). Required: an act's target is never guessed from the configured pool.",
                ),
                Arg(
                    "issue",
                    type="int",
                    help="The issue number the act lands on.",
                ),
                Arg(
                    "agent",
                    help="The claiming (or releasing) agent's name, written into the grammar's Agent: line. Required: the tool does not invent an identity.",
                ),
                Arg(
                    "batch",
                    help="The work's batch name, for a row-keyed claim ('<slug> — batch: <batch>'). The row itself is derived from the issue's derivation record, never typed; the door form carries no batch.",
                ),
                Arg(
                    "note",
                    help="Prose appended after the grammar block, as the board's real claims carry.",
                ),
                Arg(
                    "release",
                    kind="flag",
                    help="Perform the release act instead: post the /release block ending the named agent's hold, and reconcile the claimed label on the verification re-read.",
                ),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="claims-sweep",
            group="status",
            help="Sweep a repo's claim-carrying issues once, judging each through the claims ledger: the claimed label reconciled to the live claims, a lapsed claim's pool return named on its issue, a collision named with both claimants and lifted when it clears. Settings: .github/claims-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusclaimssweep:claims_sweep",
            args=(
                Arg(
                    "repo",
                    help="The repo to sweep, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sweep's settings and the status config stand in: .github/claims-sweep.yml and design/status.yaml under it (default: the working directory's tree). A tree without the settings file sweeps under the default settings.",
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
            name="claims-event",
            group="status",
            help="Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): a well-formed /claim or /release block posted, or an issue closed, gets the claims sweep's acts on that issue; anything else is ignored, its reason named. Settings: .github/claims-sweep.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusclaimssweep:claims_event",
            args=(
                Arg(
                    "repo",
                    help="The repo the event stands on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sweep's settings and the status config stand in: .github/claims-sweep.yml and design/status.yaml under it (default: the working directory's tree).",
                ),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="issue-sort",
            group="status",
            help="Sort a repo's open issues once, judging each through the rows check's own read: the row: label cache reconciled to the derivation record, the settings' default desk applied where no desk stands, each act and the suggested row named in a sort comment. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusissuesort:issue_sort",
            args=(
                Arg(
                    "repo",
                    help="The repo to sort, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree). A tree without the settings file sorts under the empty settings.",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Print what the sorter would do and change nothing: no comments, no labels.",
                ),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )
    registry.register(
        Command(
            name="issue-event",
            group="status",
            help="Handle one board event (GITHUB_EVENT_PATH / GITHUB_EVENT_NAME): an issue opened or edited, or a comment created, gets the sorter's per-issue pass; anything else is ignored, its reason named. Settings: .github/issue-sort.yml; acts through the GitHub API (GITHUB_TOKEN).",
            handler="gameright.core.statusissuesort:issue_event",
            args=(
                Arg(
                    "repo",
                    help="The repo the event stands on, as OWNER/REPO (default: the GITHUB_REPOSITORY the runner names).",
                ),
                Arg(
                    "root",
                    help="The tree the sorter's settings stand in: .github/issue-sort.yml under it (default: the working directory's tree).",
                ),
            ),
            access="write",
            posture=handler_wired(STAND_DOWN),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_claims_check
