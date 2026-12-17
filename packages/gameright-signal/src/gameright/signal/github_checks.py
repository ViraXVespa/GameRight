"""The check-rollup vocabulary (plan §3.1): a PR head's CI
state read from its check rollup, in ``sources.py``'s words.

Split from github_live.py at the file cap (GR #957): the
rollup word is the vocabulary both the live source's enrichment
read and the poll differ speak, and it stands as its own joint
beside them.
"""

from __future__ import annotations


RED_CONCLUSIONS = frozenset(
    {"FAILURE", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE", "STALE"}
)


def checks_state(rollup: list[dict]) -> tuple[str, int]:
    """A PR head's CI state from its check rollup, in
    ``sources.py``'s rollup vocabulary: (word, count).

    The word is one of "failure", "success", "pending", "none"
    (``PRRecord.checks``). The count is the number of runs on the
    head — the fact §5 #6 needs to name a zero-CI conflict as a
    conflict, not a CI failure.
    """
    count = len(rollup)
    if count == 0:
        return "none", 0
    if any((run.get("conclusion") or "") in RED_CONCLUSIONS for run in rollup):
        return "failure", count
    if all((run.get("status") or "") == "COMPLETED" for run in rollup):
        return "success", count
    return "pending", count
