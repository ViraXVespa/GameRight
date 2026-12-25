from __future__ import annotations
import json
import re
import subprocess
from .. import suiterun, watch, watchact, watchverdict


def _gh_json(path: str):
    proc = subprocess.run(
        ["gh", "api", path], capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"gh api {path} refused: "
            + (proc.stderr.strip().splitlines() or [""])[-1]
        )
    return json.loads(proc.stdout)


def _gh_text(path: str) -> str:
    # --allow-escape-sequences: a job log carries the
    # runner's own escape sequences, and gh refuses to
    # emit such a response without the flag — without
    # it the log leg silently reads empty and a
    # staleness red speciates indeterminate on its
    # annotations alone (the PR #1863 rehearsal's
    # finding, issue #1929).
    proc = subprocess.run(
        ["gh", "api", "--allow-escape-sequences", path],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        return ""
    return proc.stdout


def default_board(repo: str, pr: int) -> dict:
    """The production board read: the PR, its head's
    check runs (the canonical read), and every failing
    check's own lines — its failure annotations and
    its job log, the log bounded to its last 600
    lines, where a run's failure blocks stand repeated
    in its summary. Returns ``{pr, runs, failing}``:
    the PR object, the run facts in the verdict
    core's own shape, and the failing checks with
    their lines."""
    pr_obj = _gh_json(f"repos/{repo}/pulls/{int(pr)}")
    sha = (pr_obj.get("head") or {}).get("sha") or ""
    payload = _gh_json(
        f"repos/{repo}/commits/{sha}/check-runs?per_page=100"
    )
    runs: list[dict] = []
    failing: list[dict] = []
    for run in payload.get("check_runs") or []:
        fact = {
            "name": run.get("name") or "",
            "status": run.get("status") or "",
            "conclusion": run.get("conclusion"),
            "head_sha": run.get("head_sha") or sha,
        }
        runs.append(fact)
        if fact["status"] != "completed":
            continue
        if (fact["conclusion"] or "") in watchverdict.GREEN_CONCLUSIONS:
            continue
        lines: list[str] = []
        annotations = _gh_json(
            f"repos/{repo}/check-runs/{run['id']}/annotations"
        )
        for note in annotations or []:
            if (note.get("annotation_level") or "") != "failure":
                continue
            title = note.get("title") or ""
            message = note.get("message") or ""
            lines.append(f"{title}: {message}" if title else message)
        details = run.get("details_url") or ""
        match = re.search(r"/job/(\d+)", details)
        if match:
            log = _gh_text(
                f"repos/{repo}/actions/jobs/{match.group(1)}/logs"
            )
            if log:
                lines.extend(log.splitlines()[-600:])
        failing.append({"name": fact["name"], "lines": lines})
    return {"pr": pr_obj, "runs": runs, "failing": failing}
