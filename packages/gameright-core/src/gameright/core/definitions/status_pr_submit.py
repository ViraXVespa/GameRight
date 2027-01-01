"""Core's status command definitions: ``status pr-submit``."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_status_pr_submit(registry: Registry) -> None:
    registry.register(
        Command(
            name="pr-submit",
            group="status",
            help="Submit the branch standing in a tree as a PR, with the changelog ensured and checked inside the same act (issue #3035). The change set is derived against the base (never a supplied diff file); the change's entry is scaffolded under its versionless working name from the branch's issue when absent, and the submission is refused while it stands uncompleted, each unfilled site named; the family's change-set check runs as a step of the submission and a red check stops it before any PR opens; then the branch is pushed and the PR opened, its reference the act's result. A completed entry standing uncommitted in the tree is committed by the act alone; other uncommitted changes refuse it. With --worker and --desk named, the act's final step registers the submitting worker's interest in the PR's settling through the signal layer's standing arming act (issue #3021), the registration's standing returned beside the PR's reference; a registration that does not stand states the submission's own incompleteness. Beside pr-verify: submit opens, verify reads.",
            handler="gameright.core.statusprsubmit:pr_submit",
            args=(
                Arg(
                    "root",
                    help="Repo tree to submit from (default: the project tree the working directory is in). Its standing branch is the submission's branch.",
                ),
                Arg(
                    "base-ref",
                    help="Git ref the change set is derived against and the PR opens against (default: the base discovered for the tree — origin/HEAD, else origin/main, the discovery changelog next anchors to).",
                ),
                Arg(
                    "repo",
                    help="The repo to open the PR in, OWNER/REPO (default: read from the tree's origin remote URL).",
                ),
                Arg(
                    "slug",
                    help="The changelog entry's slug, naming the scaffolded entry next-<slug>.md outright (default: derived from the branch — its words with its issue behind them).",
                ),
                Arg(
                    "title",
                    help="The PR's title (default: the branch's issue's title, read through gh).",
                ),
                Arg(
                    "body",
                    help="The PR's body (default: composed — the entry's summary, then the closing line for the branch's issue).",
                ),
                Arg(
                    "body-file",
                    help="A file holding the PR's body; the other form of --body.",
                ),
                Arg(
                    "auto-merge",
                    kind="flag",
                    help="Arm auto-merge on the opened PR (gh pr merge --auto --merge), the house's landing form.",
                ),
                Arg(
                    "worker",
                    help="The submitting worker's identity: named, the act's final step registers its interest in the PR's settling (issue #3021), addressed to its desk. Unnamed, no registration stands — a hand submission registers none.",
                ),
                Arg(
                    "desk",
                    help="The submitting worker's desk — the address the settling's firing announces to. Required beside --worker.",
                ),
                Arg(
                    "deployment",
                    help="Deployment directory passed through to the registration's arming act, whose own connection form reads it (or the GAMERIGHT_DOMAIN_DSN environment) for the domain layer.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The pr-submit surface", "its submission of the branch"
    ),
        )
    )


#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_status_pr_submit
