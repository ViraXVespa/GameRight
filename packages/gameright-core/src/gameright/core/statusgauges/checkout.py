from __future__ import annotations
from . import ghseam
from pathlib import Path
from .. import reachability, scenarioprofile, statuspacket
from ..found import Found, _git, _root
from ..statuspacket import (
    CONFIG_REL,
    _iso,
)


def _resolve_checkout(root: Path, raw: str) -> Path:
    """A configured checkout path as the packet resolves
    it: ``~`` expanded, a relative path standing on the
    root, resolved."""
    checkout = Path(raw).expanduser()
    if not checkout.is_absolute():
        checkout = root / checkout
    return checkout.resolve()


def _remote_head(repo: str) -> tuple[str | None, str | None, str]:
    """(ref, sha, problem): the repo's default branch and
    its head commit, read through the same `gh` seam as
    every board read. A read that does not answer is a
    problem in plain words — the comparison then reads
    unmeasured, never guessed."""
    if not ghseam._gh_on_path():
        return None, None, (
            "the GitHub CLI (`gh`) is not on PATH; the "
            "default branch's head is read through it"
        )
    info = ghseam._gh_json("api", f"repos/{repo}")
    ref = info.get("default_branch") if isinstance(info, dict) else None
    if not isinstance(ref, str) or not ref:
        return None, None, _unanswered(
            f"GitHub did not name {repo}'s default branch"
        )
    commit = ghseam._gh_json("api", f"repos/{repo}/commits/{ref}")
    sha = commit.get("sha") if isinstance(commit, dict) else None
    if not isinstance(sha, str) or not sha:
        return ref, None, _unanswered(
            f"GitHub did not answer the head of {repo}'s "
            f"{ref} branch"
        )
    return ref, sha, ""


def _unanswered(problem: str) -> str:
    """A board read that did not answer, with its cause
    named when the cause is the offline posture (issue
    #948): the problem keeps its own words and gains the
    posture's, so the gauge's unmeasured reads as the one
    shared condition instead of a per-repo mystery. A read
    that fails while the network answers keeps the problem
    as it stands — the posture is named when it is the
    cause, not as a guess at one."""
    if reachability.offline():
        return f"{problem} — {reachability.posture_line()}"
    return problem


def _compare_counts(
    repo: str, base: str, head: str
) -> tuple[int, int] | None:
    """(ahead, behind) of ``base`` relative to ``head`` —
    how many commits base carries that head does not, and
    how many head carries that base does not — from
    GitHub's compare. None when the compare does not
    answer with both counts."""
    data = ghseam._gh_json("api", f"repos/{repo}/compare/{base}...{head}")
    if not isinstance(data, dict):
        return None
    ahead, behind = data.get("ahead_by"), data.get("behind_by")
    if not isinstance(ahead, int) or not isinstance(behind, int):
        return None
    return ahead, behind


def checkout_state(
    root: Path,
    repo: str,
    raw_path: str,
    remote: tuple[str | None, str | None, str],
) -> dict:
    """One configured checkout's state, measured: the
    path's existence, its HEAD, and — when both heads are
    known and differ — the compare's counts between them.
    A state the probes cannot reach is ``unmeasured`` with
    its reason; the path is named either way, which is
    the gate: a configured read path is never silent."""
    path = _resolve_checkout(root, raw_path)
    entry: dict = {
        "repo": repo, "path": raw_path, "resolved": str(path),
    }
    if not path.is_dir():
        entry["state"] = "missing"
        return entry
    if not (path / ".git").exists():
        entry["state"] = "unversioned"
        return entry
    code, out, _err = _git(path, "rev-parse", "HEAD", timeout=30)
    head = out.strip() if code == 0 else ""
    if not head:
        entry["state"] = "unmeasured"
        entry["reason"] = "git could not read the checkout's HEAD"
        return entry
    entry["head"] = head
    ref, remote_sha, problem = remote
    if ref:
        entry["ref"] = ref
    if problem or not remote_sha:
        entry["state"] = "unmeasured"
        entry["reason"] = problem or (
            f"the head of {repo}'s default branch is unknown"
        )
        return entry
    entry["remote_head"] = remote_sha
    if head == remote_sha:
        entry["state"] = "current"
        return entry
    counts = _compare_counts(repo, head, remote_sha)
    if counts is None:
        entry["state"] = "unmeasured"
        entry["reason"] = (
            "GitHub's compare of the checkout's HEAD "
            "against the default branch's head did not "
            "answer with both counts"
        )
        return entry
    ahead, behind = counts
    entry["ahead"] = ahead
    entry["behind"] = behind
    if behind and not ahead:
        entry["state"] = "behind"
    elif ahead and not behind:
        entry["state"] = "ahead"
    elif ahead and behind:
        entry["state"] = "diverged"
    else:
        entry["state"] = "unmeasured"
        entry["reason"] = (
            "the compare answered no commits between two "
            "different heads, which cannot be reconciled"
        )
    return entry
