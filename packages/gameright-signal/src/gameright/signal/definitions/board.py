from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .standup import _cmd


def _register_3(registry: Registry) -> None:
    registry.register(_cmd(
        "gh-access",
        "The GitHub access token's standing read (issue #1586): the token component's verification act — the host's access classified from gh auth status plus one bounded read per watched repo: standing (account named, watched repos read back), absent (no gh, or no authentication standing), rejected (GitHub refuses the read), or cannot-read naming the repo. Read-only; the token's value is never read — the account login is the most it names.",
        "gh_access_cmd",
        args=(
            Arg("repos", help="Comma-separated watched repos, e.g. owner/repo,owner/repo (without --deployment)."),
            Arg("deployment", help="Deployment directory: the watched repos are its config's own."),
        ),
    ))
    registry.register(_cmd(
        "board-reconcile",
        "The board-state reconciler (issue #1140): one run over the named repos' boards — the reconcile set (blocked labels whose bars have discharged) and the flag set (judgment cases), reported; under --apply, acted and posted. Under --apply with a journal named, the flags are also emitted into the journal as events and routed (issue #1183), and the grouping axis's flags are journal-carried, not posted (issue #1368).",
        "board_reconcile_cmd",
        args=(
            Arg("repos", help="Comma-separated repos, e.g. owner/repo,owner/repo."),
            Arg("grace-hours", type="float", help="The untriaged-filing grace window in hours (default 24)."),
            Arg("apply", kind="flag", help="Act the plan: remove the discharged blocked labels, record the acts, post the flags — and, with a journal named, emit the flags as journal events (the grouping flags journal-carried, not posted). Without it the run only reports."),
            Arg("face-exception", help="Comma-separated grouping flags that must reach a human, each in the form owner/repo#number:form — the named exception to the grouping flags' journal carry (issue #1368): each posts once on its face and stands."),
            Arg("deployment", help="Deployment directory (for the emission's journal, inbox, and board_desks record)."),
            Arg("journal", help="Journal path for the emission (without --deployment)."),
            Arg("desks", help="Board-desks record file (JSON: repo -> the owning desk's name); default: the deployment's board_desks."),
            Arg("state", help="Flag latch state file (default: board-flag-state.json beside the deployment or journal)."),
            Arg("inbox", help="Signal inbox JSONL for the routed flags (default: the deployment's)."),
        ),
    ))
    registry.register(_cmd(
        "figcheck",
        "The standing figure reconciliation pass (issues #1539-#1542): one run comparing the served record's figures against their primaries — the runtime's live seats, the queue's own snapshot, the journal's own count — reported; under --apply, the cycle's emission lands in the journal (the queue figures' corrections, one reconcile.diverged per standing divergence, and the queue read's standing; the pass writes no receipt for its own cycle).",
        "figcheck_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("runtime-root", help="The runtime's agents root (the live seat record's home); default: the deployment's agents_root, else ~/agents. An unreadable root leaves the workers figure uncompared, named in the report."),
            Arg("queue-state", help="Queue-state document (the live read's snapshot shape): the queue figures' primary, read from the document instead of the live queue."),
            Arg("queue-host", help="The queue host for the live queue read (default: the deployment's declared queue host)."),
            Arg("queue-dir", help="The queue directory on its host (default: the deployment's declared queue directory)."),
            Arg("queue-ssh-config", help="The ssh client config for the live queue read."),
            Arg("apply", kind="flag", help="Append the cycle's emission to the journal. Without it the run only reports."),
        ),
    ))
    registry.register(_cmd(
        "merge-regen",
        "The merge-event regeneration trigger (issue #1591): one run over the journal's new pr.merged events — each merge into a configured target branch fires the standing render act (gameright setup generate's remake) on the target's managed checkout, so generated surfaces regenerate because the merge happened, not because a seat paid a merge-up. Reported; under --apply, each fire's outcome lands in the journal: regen.rendered (committed to the branch), regen.current (the read fired, the tree already stood current), or regen.failed (the failure in plain words — a failed fire lags surfaces, never breaks sources).",
        "merge_regen_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its journal and regen_targets)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("targets", help="Regen targets record file (JSON: repo -> {branches, checkout, remote, identity_name, identity_email}); default: the deployment's regen_targets."),
            Arg("state", help="Cursor state file (default: merge-regen-state.json beside the deployment or journal). The cursor is a reading bound only — outcomes stand in the journal and re-derive their own stand-downs."),
            Arg("apply", kind="flag", help="Fire the acts and append the outcomes. Without it the run only reports the fires standing due."),
        ),
    ))
    registry.register(_cmd(
        "metrics",
        "The four measures over a deployment's journal and signal record (latency, lost waits, coverage, cost per landing).",
        "metrics_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("inbox", help="Signal inbox JSONL (default: the deployment's)."),
            Arg("repos", help="Comma-separated repos — when given, the lost-waits census joins the measures."),
        ),
    ))
    registry.register(_cmd(
        "gpu-account",
        "The GPU lane's productive account over a stated window (issue #1330): the fold over the journal's gpu.* events — who held the card and for how long, what completed, the productive/background split, and waiting with its causes. The queue's records (a --queue-state document, the live read's shape) are the lane's second source.",
        "gpu_account_cmd",
        args=(
            Arg("deployment", help="Deployment directory."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("from", help="Window start: epoch seconds or an ISO stamp (naive read as UTC). Default: 24 hours before --to."),
            Arg("to", help="Window end: epoch seconds or an ISO stamp (naive read as UTC). Default: now."),
            Arg("queue-state", help="Queue-state document (the live read's snapshot shape): the lane's second source — without it the account names the lane gap."),
        ),
    ))
