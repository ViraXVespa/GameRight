from __future__ import annotations
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from .. import platformfact
from .. import statusactive, statuspacket
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso
from .grammar import _QUEUE_PENDING_RE, _QUEUE_RUNNING_RE, _SUBSTRATE_TIMEOUT


def _substrate_output(
    command: str, root: Path
) -> tuple[str | None, str]:
    """(stdout, problem) for one declared substrate command:
    the command the watch config names, run without a shell
    in the watching tree, on a 30-second fuse. Any failure —
    the command cannot be run, it exits non-zero, it overruns
    the fuse — is a problem in plain words, and no output:
    the gate names an unread substrate, it never guesses
    past one."""
    tokens = [
        os.path.expanduser(token) for token in platformfact.split_command(command)
    ]
    if not tokens:
        return None, "the declared command is empty"
    try:
        result = subprocess.run(
            tokens,
            capture_output=True,
            text=True,
            timeout=_SUBSTRATE_TIMEOUT,
            cwd=str(root),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"the command could not be run ({exc})"
    if result.returncode != 0:
        return None, f"the command exited {result.returncode}"
    return result.stdout, ""


def read_substrates(
    commands: dict[str, str], root: Path
) -> dict[str, dict]:
    """Every mechanism kind's substrate state for one run:
    ``{kind: {"command", "output", "problem"}}`` — the
    command the config declared ("" when it declared none),
    its output when it ran, and the problem when it could
    not be read. Undeclared kinds are recorded as such, so
    the section names what it stood on and what it lacked."""
    substrates: dict[str, dict] = {}
    for kind in statuspacket.MECHANISM_KINDS:
        command = commands.get(kind, "")
        if not command:
            substrates[kind] = {
                "command": "",
                "output": None,
                "problem": "",
            }
            continue
        output, problem = _substrate_output(command, root)
        substrates[kind] = {
            "command": command,
            "output": output,
            "problem": problem,
        }
    return substrates


def _queue_counts(output: str) -> tuple[int, int] | None:
    """(pending, running) from a queue status read, or None
    when the output names neither count — the laptop queue's
    status prints ``pending: N`` / ``running: N`` headers,
    and a substrate answering in another shape is a read the
    gate cannot stand on, named as such by the caller."""
    pending = _QUEUE_PENDING_RE.search(output)
    running = _QUEUE_RUNNING_RE.search(output)
    if pending is None and running is None:
        return None
    return (
        int(pending.group(1)) if pending else 0,
        int(running.group(1)) if running else 0,
    )


def _probe(number: int, hint: str, order: list[str]) -> dict:
    """One board number's state beyond the open sets: the
    first repo in ``order`` carrying it as a PR or an issue
    decides — open there is live, closed or merged is spent.
    A number no repo in the order carries is absent. Probes
    run only when every watched board's open sets were read,
    so a failed `gh` cannot masquerade as absence."""
    for repo in order:
        record = _gh_json(
            "pr", "view", str(number), "--repo", repo,
            "--json", "state,mergedAt",
        )
        if isinstance(record, dict) and record.get("state"):
            state = str(record["state"])
            return {
                "state": "open" if state == "OPEN" else "spent",
                "repo": repo,
                "via": "pr",
                "merged": bool(record.get("mergedAt"))
                or state == "MERGED",
            }
        record = _gh_json(
            "issue", "view", str(number), "--repo", repo,
            "--json", "state",
        )
        if isinstance(record, dict) and record.get("state"):
            state = str(record["state"])
            return {
                "state": "open" if state == "OPEN" else "spent",
                "repo": repo,
                "via": "issue",
                "merged": False,
            }
    return {"state": "absent", "repo": "", "via": "", "merged": False}


def _resolve_one(
    ref: dict, boards: list[dict], by_repo: dict[str, dict]
) -> dict:
    """One board reference's resolution: open on a watched
    board (the hint's repo first when it names one, then the
    watched boards in config order), else — when every open
    set was read — the probe's spent/absent answer, else
    unknown: a board that could not be read leaves the
    reference unverified, never absent."""
    number = ref["number"]
    hint = ref["repo"]
    watched = [board["repo"] for board in boards]
    order = ([hint] if hint else []) + [
        repo for repo in watched if repo != hint
    ]
    for repo in order:
        board = by_repo.get(repo)
        if board is None:
            continue
        if board["open_prs"] and number in board["open_prs"]:
            return {
                "state": "open", "repo": repo, "via": "pr",
                "merged": False,
            }
        if board["open_issues"] and number in board["open_issues"]:
            return {
                "state": "open", "repo": repo, "via": "issue",
                "merged": False,
            }
    if any(
        board["open_prs"] is None or board["open_issues"] is None
        for board in boards
    ):
        return {"state": "unknown", "repo": "", "via": "", "merged": False}
    return _probe(number, hint, order)


def resolve_references(
    steps: list[dict], boards: list[dict]
) -> dict[tuple[str, int], dict]:
    """Every board reference's resolution, keyed by
    (repo hint, number): the reads the compute stands on,
    gathered once, so the compute itself is pure."""
    by_repo = {board["repo"]: board for board in boards}
    resolutions: dict[tuple[str, int], dict] = {}
    for step in steps:
        for ref in step["references"]:
            if ref["kind"] != "board":
                continue
            key = (ref["repo"], ref["number"])
            if key not in resolutions:
                resolutions[key] = _resolve_one(ref, boards, by_repo)
    return resolutions


def _read_boards(
    repos: list[str], moment: datetime
) -> list[dict]:
    """The standalone run's boards: per watched repo, the
    open PR and issue number sets and the live-claim count
    (step 1's read, reused), a None set/count marking the
    half that could not be read and the problem naming why —
    an unread board is an unknown, never a zero."""
    boards: list[dict] = []
    gh_problem = ""
    if not _gh_on_path():
        gh_problem = (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads the boards through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    for repo in repos:
        if gh_problem:
            boards.append(
                {
                    "repo": repo,
                    "open_prs": None,
                    "open_issues": None,
                    "live_claims": None,
                    "problem": gh_problem,
                }
            )
            continue
        pr_records = _gh_json(
            "pr", "list", "--repo", repo, "--state", "open",
            "--limit", "1000", "--json", "number",
        )
        issue_records = _gh_json(
            "issue", "list", "--repo", repo, "--state", "open",
            "--limit", "1000", "--json", "number",
        )
        problem = ""
        open_prs: set[int] | None = None
        open_issues: set[int] | None = None
        if isinstance(pr_records, list) and isinstance(
            issue_records, list
        ):
            open_prs = {
                int(rec["number"]) for rec in _entries(pr_records)
            }
            open_issues = {
                int(rec["number"])
                for rec in _entries(issue_records)
            }
        else:
            problem = (
                f"could not read the open PRs and issues of "
                f"{repo} through `gh` (no network, or `gh` is "
                "not signed in)"
            )
        claims, claims_problem = statusactive._read_claims(
            repo, moment
        )
        boards.append(
            {
                "repo": repo,
                "open_prs": open_prs,
                "open_issues": open_issues,
                "live_claims": (
                    len(claims) if claims is not None else None
                ),
                "problem": problem or claims_problem,
            }
        )
    return boards
