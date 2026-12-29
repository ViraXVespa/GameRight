"""The probe run's seams (issue #963): every act
the runner takes outside the status tool's own
code — the board acts through `gh`, the claim
acts through the tool's own claim act, the worker
emissions through the deployment's standing emit
route, and the pr-verify reads through the tool's
own CLI in its two forms. Each seam returns its
record or its problem in plain words; a seam that
fails makes its probe invalid, never diverged —
the harness's malfunction files nothing.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path


def _run(argv: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
    try:
        done = subprocess.run(
            argv, cwd=str(cwd) if cwd else None,
            capture_output=True, text=True, timeout=300,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", f"the act {argv[0]!r} could not run: {exc}"
    return done.returncode, done.stdout, done.stderr


def gh_issue_create(
    repo: str, title: str, body: str
) -> tuple[int, str]:
    """(issue number, problem): the probe issue's
    creation act — the number is the known answer's
    anchor, recorded from the act itself."""
    code, out, err = _run(
        [
            "gh", "issue", "create", "--repo", repo,
            "--title", title, "--body", body,
        ]
    )
    if code != 0:
        return 0, f"gh issue create on {repo} failed: {err.strip()}"
    url = out.strip().splitlines()[-1] if out.strip() else ""
    try:
        return int(url.rstrip("/").rsplit("/", 1)[-1]), ""
    except ValueError:
        return 0, f"gh issue create answered without an issue URL: {out!r}"


def gh_issue_assign(repo: str, issue: int, who: str, add: bool) -> str:
    flag = "--add-assignee" if add else "--remove-assignee"
    code, _out, err = _run(
        ["gh", "issue", "edit", str(issue), "--repo", repo, flag, who]
    )
    if code != 0:
        return f"gh issue edit {flag} on {repo}#{issue} failed: {err.strip()}"
    return ""


def gh_issue_close(repo: str, issue: int, comment: str) -> str:
    code, _out, err = _run(
        [
            "gh", "issue", "close", str(issue), "--repo", repo,
            "--comment", comment,
        ]
    )
    if code != 0:
        return f"gh issue close on {repo}#{issue} failed: {err.strip()}"
    return ""


def emit(
    deployment: Path, kind: str, worker: str, issue_ref: str, line: str
) -> str:
    """One started/finished emission through the
    deployment's own emit route — the same act the
    desks' dispatch takes, in the deployment's own
    form."""
    python = deployment / "staffing-venv" / "bin" / "python"
    code, _out, err = _run(
        [
            str(python), "-m", "gameright", "signal", "emit", kind,
            "--worker", worker, "--issue", issue_ref,
            "--desk", "GameRight", "--line", line,
            "--deployment", str(deployment),
        ],
        cwd=deployment,
    )
    if code != 0:
        return f"the {kind} emission for {worker} failed: {err.strip()}"
    return ""


def gh_check_runs(repo: str, sha: str) -> tuple[dict | None, str]:
    """The board's check-runs record for one head,
    read through the API independently of the serve
    — the file form's handed read."""
    code, out, err = _run(
        [
            "gh", "api", f"repos/{repo}/commits/{sha}/check-runs",
            "--method", "GET", "-f", "per_page=100",
        ]
    )
    if code != 0:
        return None, f"the check-runs read for {sha} failed: {err.strip()}"
    try:
        return {"check_runs": json.loads(out)["check_runs"]}, ""
    except (ValueError, KeyError, TypeError) as exc:
        return None, f"the check-runs read for {sha} did not parse: {exc}"


def gh_pr_read(repo: str, pr: int) -> tuple[dict | None, str]:
    """The board's PR read in the connector's own
    shape — the API's PR object whole (state,
    merged_at, mergeable_state, head, body), the
    read the file form's judge lifts its facts
    from. A thinned hand-shaped read leaves halves
    of the verdict uncertified: the body scan
    stands unrun without a body, and mergeability
    is unknown without the object's own fields."""
    code, out, err = _run(
        ["gh", "api", f"repos/{repo}/pulls/{pr}"]
    )
    if code != 0:
        return None, f"the PR read for {repo}#{pr} failed: {err.strip()}"
    try:
        data = json.loads(out)
    except ValueError as exc:
        return None, f"the PR read for {repo}#{pr} did not parse: {exc}"
    if not isinstance(data, dict) or "state" not in data:
        return None, f"the PR read for {repo}#{pr} is not a PR object"
    return data, ""


def pr_verify_fields(argv: list[str]) -> tuple[dict | None, str]:
    """Run the tool's own pr-verify in one form and
    lift its verdict fields from the RESULT line —
    the reading its ordinary reader takes."""
    code, out, err = _run(argv)
    fields: dict = {}
    for line in out.splitlines():
        if line.startswith("RESULT"):
            for piece in line.split():
                if "=" in piece:
                    key, _, value = piece.partition("=")
                    fields[key] = value
    if not fields:
        return None, (
            f"pr-verify answered without a RESULT line "
            f"(exit {code}): {(err or out).strip()[:200]}"
        )
    return fields, ""
