"""affectedverdict — the local run's standing-verdict read.

Prove's two halves divide the work; they do not repeat it
(design/prove-selection-two-halves.md). The board half earns a
head's verdict in CI; the local half, handed the same head,
reads that verdict where one stands instead of re-performing
it (issue #2090, act 4 — the repetition machinery's local
direction; the board's own roads stand in
design/prove-selection-repetition.md).

The read, performed once by ``affected-tests --run`` on its
default derivation before any suite runs:

- The working tree must be clean — the changed set the local
  derivation judges is exactly the committed diff the board
  judged; an uncommitted path is content no verdict covers.
- Road one — a settled green ``tests`` check run names HEAD
  itself, produced by a run whose event is push or
  workflow_dispatch: a full-form verdict (the corpus, or the
  dispatched form) earned over this commit's own tree, which
  covers any selection the local derivation draws from it.
- Road two — HEAD is a pull request's head, that PR's
  ``tests`` verdict stands settled green (a settled green run
  of that name produced by the PR's own pull-request run),
  and the PR's merge commit's tree is byte-identical to
  HEAD's tree: the composed tree the board judged is the
  tree standing here, over the same fork point, so the
  board's selection and the local one are one derivation over
  one tree. The caller confirms the local selection stands
  inside the PR selection before standing down.

Every step fails closed: no gh, no network, an unparseable
remote, an ambiguous PR, a moved tree — the read stands down
with its reason named and the selection runs exactly as
before. The failure mode is a duplicate run, never a missed
verdict. The read is a single pass; it never polls.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

_GH_TIMEOUT = 30


def _subprocess_run(args: list[str], cwd: Path) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            args, cwd=cwd, capture_output=True, text=True, timeout=_GH_TIMEOUT
        )
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return proc.returncode, proc.stdout


def _git(root: Path, run_cmd, *args: str) -> str | None:
    code, out = run_cmd(["git", *args], root)
    if code != 0:
        return None
    return out.strip()


def _gh_json(root: Path, run_cmd, path: str):
    code, out = run_cmd(["gh", "api", path], root)
    if code != 0 or not out.strip():
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None


_REMOTE_PATTERNS = (
    re.compile(r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$"),
)


def _repo_slug(root: Path, run_cmd) -> str | None:
    url = _git(root, run_cmd, "remote", "get-url", "origin")
    if not url:
        return None
    for pattern in _REMOTE_PATTERNS:
        match = pattern.search(url.strip())
        if match:
            return f"{match.group(1)}/{match.group(2)}"
    return None


def _settled_tests_runs(root: Path, run_cmd, repo: str, sha: str) -> list[dict]:
    """The commit's settled green ``tests`` check runs: the
    standing-verdicts read the board's own step performs
    (issue #1652), in the canonical check-runs shape."""
    data = _gh_json(root, run_cmd, f"repos/{repo}/commits/{sha}/check-runs?per_page=100")
    if not isinstance(data, dict):
        return []
    return [
        run
        for run in data.get("check_runs", [])
        if run.get("name") == "tests"
        and run.get("status") == "completed"
        and run.get("conclusion") == "success"
    ]


def _producing_run(root: Path, run_cmd, repo: str, check_run: dict) -> dict | None:
    """The workflow run that produced a check run, read from
    the run id its details URL names."""
    details = check_run.get("details_url") or ""
    match = re.search(r"/actions/runs/(\d+)/", details)
    if not match:
        return None
    data = _gh_json(root, run_cmd, f"repos/{repo}/actions/runs/{match.group(1)}")
    return data if isinstance(data, dict) else None


def standing_verdict(root: Path, run_cmd=_subprocess_run) -> tuple[str, str, int | None]:
    """(kind, reason, pr_number): kind is "full" (road one —
    the verdict covers any selection from this tree), "pr"
    (road two — the caller confirms the local selection
    stands inside the PR selection named), or "" when no
    verdict stands, with reason naming why the read stood
    down. Every uncertainty returns "" — a duplicate run,
    never a missed verdict."""
    head = _git(root, run_cmd, "rev-parse", "HEAD")
    if not head:
        return "", "no HEAD resolves in this tree", None
    status = _git(root, run_cmd, "status", "--porcelain")
    if status is None:
        return "", "the working tree's state could not be read", None
    if status:
        return "", "the working tree carries uncommitted changes no verdict covers", None
    repo = _repo_slug(root, run_cmd)
    if not repo:
        return "", "no GitHub remote resolves for this tree", None
    settled = _settled_tests_runs(root, run_cmd, repo, head)
    if not settled:
        return "", f"no settled green tests verdict names {head[:12]}", None
    for check_run in settled:
        run = _producing_run(root, run_cmd, repo, check_run)
        if run is None:
            continue
        event = run.get("event")
        if event in ("push", "workflow_dispatch") and run.get("head_sha") == head:
            return (
                "full",
                f"run {run.get('id')} ({event}) settled the full tests "
                f"verdict green on {head[:12]} itself",
                None,
            )
    # Road two: the PR's own verdict, over a composed tree
    # byte-identical to the tree standing here.
    head_tree = _git(root, run_cmd, "rev-parse", "HEAD^{tree}")
    if not head_tree:
        return "", "HEAD's tree could not be read", None
    pulls = _gh_json(root, run_cmd, f"repos/{repo}/commits/{head}/pulls")
    if not isinstance(pulls, list):
        return "", "the head's pull requests could not be read", None
    for pull in pulls:
        if (pull.get("head") or {}).get("sha") != head:
            continue
        number = pull.get("number")
        detail = _gh_json(root, run_cmd, f"repos/{repo}/pulls/{number}")
        if not isinstance(detail, dict):
            continue
        merge_sha = detail.get("merge_commit_sha")
        if not merge_sha:
            continue
        commit = _gh_json(root, run_cmd, f"repos/{repo}/commits/{merge_sha}")
        if not isinstance(commit, dict):
            continue
        merge_tree = (commit.get("commit") or {}).get("tree", {}).get("sha")
        if merge_tree != head_tree:
            continue
        head_ref = (detail.get("head") or {}).get("ref")
        for check_run in settled:
            run = _producing_run(root, run_cmd, repo, check_run)
            if (
                run is not None
                and run.get("event") == "pull_request"
                and run.get("head_branch") == head_ref
            ):
                return (
                    "pr",
                    f"PR #{number}'s tests verdict stands settled green "
                    f"(run {run.get('id')}), and its merge tree is "
                    f"byte-identical to {head[:12]}'s tree",
                    number,
                )
    return "", "no standing verdict's road settles for this head", None
