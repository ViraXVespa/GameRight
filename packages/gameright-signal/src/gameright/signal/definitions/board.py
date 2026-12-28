from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry, flag, read_form
from .standup import _cmd


def _register_3(registry: Registry) -> None:
    registry.register(_cmd(
        "gh-access",
        "The GitHub access token's standing read (issue #1586): the token component's verification act — the host's access classified from gh auth status plus one bounded read per watched repo: standing (account named, watched repos read back), absent (no gh, or no authentication standing), rejected (GitHub refuses the read), or cannot-read naming the repo. Read-only; the token's value is never read — the account login is the most it names.",
        "gh_access_cmd",
        args=(
            Arg("repos", help="Comma-separated watched repos, e.g. owner/repo,owner/repo (without --deployment)."),
            Arg("deployment", help="Deployment directory: the watched repos are its config's own."),
        ), access="read",
    ))
    registry.register(_cmd(
        "board-reconcile",
        "The board-state reconciler (issue #1140): one run over the named repos' boards — the reconcile set (blocked labels whose bars have discharged) and the flag set (judgment cases), reported; under --apply, acted and posted.",
        "board_reconcile_cmd",
        args=(
            Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),
            Arg("grace-hours", type="float", help="The untriaged-filing grace window in hours (default 24)."),
            Arg("apply", kind="flag", help="Act the plan: remove the discharged blocked labels, record the acts, post the flags. Without it the run only reports."),
        ), access=lambda a: flag(a, "apply"), posture=read_form(
        (("apply", False),), "the reconcile read, unapplied", specimens=({"apply": True}, {})),
    ))

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = _register_3
