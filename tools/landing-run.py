#!/usr/bin/env python3
"""The landing-procedure runner (issue #1039).

Landing a PR — and, in its release form, cutting a
release — is a denominated procedure: pr-verify reads in
the settled-cluster form, merge on green, read-backs
from the board; for a release, the tag on the merge
commit, the Publish dispatch on main, the PyPI
read-back, the Release object, and the merge commit's
own checks re-read to the landing verdict. An agent
shepherding those steps spends its attention on the
procedure instead of at its failure points, so the
procedure stands here as one script (the Author's
standing rule: everything deterministic should be
deterministic). The runner executes the happy path in
order, verifies each step in the standing forms, and
**stops and signals at the first check that fails** —
the signal wakes the desk, and the judgment residue
(defect, flake, conflict, stacked state, the
landing-cure calls) is exercised there, by an agent,
never before the failure and never by the script.

The steps, each printed as it stands:

  read        the PR read and its head's check-runs,
              fetched through `gh` into the canonical
              files pr-verify judges.
  judge       pr-verify, polled: an unsettled read is
              a wait, re-read at the poll interval; a
              settled red (no runs outstanding, failures
              named) stops the run; a head that moves
              restarts the judgement on the new head.
              Only a settled PASS — green and mergeable
              — proceeds.
  merge       `gh pr merge --merge`: the merge-commit
              form, never a squash.
  read-back   the PR read again: state merged, the
              merge sha named. The board, not the
              merge call, is the record.

With ``--release X.Y.Z`` the run continues:

  tag         the tag `vX.Y.Z` created on the merge
              commit through the API and read back —
              the ref's object must be the merge sha.
  publish     the Publish workflow dispatched on main
              and watched to its conclusion; anything
              but success stops the run.
  pypi        every distribution the tree declares —
              the root project's name and each package's,
              read from the tree's own pyprojects, never
              a hand-kept list — read back on PyPI at
              the release version.
  release     the GitHub Release object created on
              the tag from ``--notes-file`` and read
              back standing on that tag.
  post-checks the merge commit's check-runs re-read
              under the merged PR read, polled to
              pr-verify's landing verdict: RESULT PASS,
              state landed.

Every step's failure prints `SIGNAL: step <name> —
<evidence>` with the evidence the step read, and the
run exits non-zero having moved nothing past that
step. Timeouts are arguments, not constants: a judge
or publish wait that outlasts its bound signals with
the last verdict it read.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _created_at(run: dict) -> datetime | None:
    raw = run.get("createdAt") or ""
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None

_RESULT_RE = re.compile(r"^RESULT (PASS|FAIL)\b(.*)$", re.MULTILINE)
_FIELD_RE = re.compile(r"(\w+)=(\[[^\]]*\]|\S+)")


def _run(argv: list[str], timeout: int = 300) -> tuple[int, str, str]:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", f"{argv[0]}: could not run ({exc})"
    return done.returncode, done.stdout, done.stderr


class Signal(Exception):
    """A step failed: stop here, move nothing past it."""

    def __init__(self, step: str, evidence: str):
        super().__init__(step)
        self.step = step
        self.evidence = evidence


def _gh_json(gh: str, argv: list[str], step: str) -> object:
    code, out, err = _run([gh, *argv])
    if code != 0:
        raise Signal(step, (err.strip() or out.strip()
                            or f"gh {' '.join(argv)} failed"))
    try:
        return json.loads(out)
    except json.JSONDecodeError as exc:
        raise Signal(step, f"gh {' '.join(argv)} returned unparseable output ({exc})")


def _verdict(gameright: str, check_runs: Path, pr_read: Path,
             step: str = "judge") -> dict:
    """One pr-verify read, as fields: pass, settled,
    outstanding, failing, and the raw RESULT line."""
    code, out, err = _run([gameright, "status", "pr-verify",
                           "--check-runs", str(check_runs),
                           "--pr-read", str(pr_read)])
    text = out + err
    match = _RESULT_RE.search(text)
    if not match:
        raise Signal(step, f"pr-verify printed no RESULT line:\n{text.strip()}")
    fields = dict(_FIELD_RE.findall(match.group(2)))
    try:
        outstanding = int(fields.get("outstanding", "0"))
    except ValueError:
        outstanding = 0
    return {
        "pass": match.group(1) == "PASS",
        "state": fields.get("state", ""),
        "outstanding": outstanding,
        "failing": fields.get("failing", "[]"),
        "line": match.group(0).strip(),
        "text": text,
    }


def _fetch_reads(gh: str, repo: str, pr: int, workdir: Path,
                 step: str) -> tuple[dict, Path, Path]:
    """The canonical pair pr-verify judges, freshly read."""
    pr_data = _gh_json(gh, ["api", f"repos/{repo}/pulls/{pr}"], step)
    head = (pr_data.get("head") or {}).get("sha", "")
    runs = _gh_json(gh, ["api", f"repos/{repo}/commits/{head}/check-runs?per_page=100"], step)
    pr_file = workdir / "pr-read.json"
    cr_file = workdir / "check-runs.json"
    pr_file.write_text(json.dumps(pr_data), encoding="utf-8")
    cr_file.write_text(json.dumps(runs), encoding="utf-8")
    return pr_data, pr_file, cr_file


def judge(gh: str, gameright: str, repo: str, pr: int, workdir: Path,
          settle_timeout: int, poll: float) -> dict:
    """Poll pr-verify to a settled verdict on the PR's
    standing head; return the merged-form PR data on PASS."""
    deadline = time.monotonic() + settle_timeout
    head_seen = ""
    while True:
        pr_data, pr_file, cr_file = _fetch_reads(gh, repo, pr, workdir, "judge")
        head = (pr_data.get("head") or {}).get("sha", "")
        if head_seen and head != head_seen:
            print(f"judge: the head moved ({head_seen[:8]} -> {head[:8]}); "
                  f"the judgement restarts on the new head")
        head_seen = head
        verdict = _verdict(gameright, cr_file, pr_file)
        if verdict["pass"]:
            print(f"judge: settled PASS on {head[:8]} — green and mergeable")
            return pr_data
        settled_red = (verdict["outstanding"] == 0
                       and verdict["failing"] not in ("[]", ""))
        if settled_red:
            raise Signal("judge", f"settled red on {head[:8]}: "
                                  f"failing={verdict['failing']}\n{verdict['line']}")
        if time.monotonic() > deadline:
            raise Signal("judge", f"no settled PASS within {settle_timeout}s; "
                                   f"the last verdict stands as the evidence:\n"
                                   f"{verdict['line']}")
        print(f"judge: not settled ({verdict['state'] or 'unsettled'}, "
              f"{verdict['outstanding']} outstanding); re-reading")
        time.sleep(poll)


def land_pr(gh: str, gameright: str, repo: str, pr: int, workdir: Path,
            settle_timeout: int, poll: float) -> str:
    """The PR form: judge, merge, read back. Returns the
    merge sha the board records."""
    judge(gh, gameright, repo, pr, workdir, settle_timeout, poll)
    code, out, err = _run([gh, "pr", "merge", str(pr), "--merge", "--repo", repo])
    if code != 0:
        raise Signal("merge", (err.strip() or out.strip()
                               or "gh pr merge failed"))
    print(f"merge: PR #{pr} merged in the merge-commit form")
    pr_data = _gh_json(gh, ["api", f"repos/{repo}/pulls/{pr}"], "read-back")
    merge_sha = pr_data.get("merge_commit_sha") or ""
    if pr_data.get("state") != "closed" or not pr_data.get("merged") or not merge_sha:
        raise Signal("read-back", f"the board does not record the landing: "
                                  f"state={pr_data.get('state')} "
                                  f"merged={pr_data.get('merged')}")
    print(f"read-back: the board records PR #{pr} merged at {merge_sha}")
    return merge_sha


def tree_dists(root: Path) -> list[str]:
    """The tree's distribution list, from its own
    pyprojects — the publish workflow's rule (issue
    #336): never a hand-kept copy in the runner."""
    names = []
    for pyproject in [root / "pyproject.toml",
                      *sorted((root / "packages").glob("*/pyproject.toml"))]:
        if not pyproject.exists():
            continue
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        name = (data.get("project") or {}).get("name")
        if name:
            names.append(name)
    return names


def pypi_read(name: str, version: str, base: str) -> tuple[bool, str]:
    """One distribution's read-back on PyPI at a version."""
    url = f"{base.rstrip('/')}/{name}/{version}/json"
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # the read failed; that is the evidence
        return False, f"{url}: {exc}"
    found = (payload.get("info") or {}).get("version", "")
    if found != version:
        return False, f"{url}: PyPI names version {found!r}, not {version!r}"
    return True, f"{name} {version} stands on PyPI"


def release_steps(gh: str, gameright: str, repo: str, pr: int, merge_sha: str,
                  version: str, root: Path, notes_file: str, workdir: Path,
                  settle_timeout: int, poll: float, pypi_base: str) -> None:
    tag = f"v{version}"
    # tag: created on the merge commit, read back.
    created = _gh_json(gh, ["api", f"repos/{repo}/git/refs", "-f",
                            f"ref=refs/tags/{tag}", "-f", f"sha={merge_sha}"], "tag")
    ref = _gh_json(gh, ["api", f"repos/{repo}/git/ref/tags/{tag}"], "tag")
    obj_sha = ((ref or {}).get("object") or {}).get("sha", "")
    if obj_sha != merge_sha:
        raise Signal("tag", f"the tag {tag} stands on {obj_sha or 'nothing'}, "
                            f"not the merge commit {merge_sha}")
    print(f"tag: {tag} stands on the merge commit {merge_sha}")

    # publish: dispatch on main, watch to the conclusion.
    # Only a run created at or after the dispatch counts —
    # an earlier release's completed run is not this
    # dispatch's conclusion.
    dispatched_at = datetime.now(timezone.utc) - timedelta(seconds=30)
    code, out, err = _run([gh, "workflow", "run", "publish.yml",
                           "--repo", repo, "--ref", "main"])
    if code != 0:
        raise Signal("publish", (err.strip() or out.strip()
                                 or "the Publish dispatch failed"))
    print("publish: the Publish workflow is dispatched on main")
    deadline = time.monotonic() + settle_timeout
    run_id = None
    while True:
        runs = _gh_json(gh, ["run", "list", "--repo", repo,
                             "--workflow", "publish.yml", "--branch", "main",
                             "--limit", "5", "--json",
                             "databaseId,status,conclusion,createdAt"], "publish")
        candidates = [
            r for r in runs
            if r.get("status") == "completed"
            and _created_at(r) is not None and _created_at(r) >= dispatched_at
        ]
        if candidates:
            latest = candidates[0]
            run_id = latest.get("databaseId")
            if latest.get("conclusion") != "success":
                raise Signal("publish", f"the Publish run {run_id} concluded "
                                        f"{latest.get('conclusion')}, not success")
            break
        if time.monotonic() > deadline:
            raise Signal("publish", f"no completed Publish run within "
                                    f"{settle_timeout}s of the dispatch")
        time.sleep(poll)
    print(f"publish: run {run_id} concluded success")

    # pypi: every distribution the tree declares, at the version.
    dists = tree_dists(root)
    if not dists:
        raise Signal("pypi", f"no distributions read from the tree at {root}")
    for name in dists:
        ok, evidence = pypi_read(name, version, pypi_base)
        if not ok:
            raise Signal("pypi", evidence)
        print(f"pypi: {evidence}")

    # release: the Release object on the tag, read back.
    code, out, err = _run([gh, "release", "create", tag, "--repo", repo,
                           "--title", tag, "--notes-file", notes_file])
    if code != 0:
        raise Signal("release", (err.strip() or out.strip()
                                 or "gh release create failed"))
    view = _gh_json(gh, ["release", "view", tag, "--repo", repo,
                         "--json", "tagName"], "release")
    if (view or {}).get("tagName") != tag:
        raise Signal("release", f"the Release object does not stand on {tag}")
    print(f"release: the Release object stands on {tag}")

    # post-checks: the merge commit's own checks, to the
    # landing verdict under the merged PR read.
    deadline = time.monotonic() + settle_timeout
    while True:
        pr_data = _gh_json(gh, ["api", f"repos/{repo}/pulls/{pr}"], "post-checks")
        runs = _gh_json(gh, ["api", f"repos/{repo}/commits/{merge_sha}/check-runs?per_page=100"],
                        "post-checks")
        pr_file = workdir / "pr-merged.json"
        cr_file = workdir / "cr-merge.json"
        pr_file.write_text(json.dumps(pr_data), encoding="utf-8")
        cr_file.write_text(json.dumps(runs), encoding="utf-8")
        verdict = _verdict(gameright, cr_file, pr_file, step="post-checks")
        if verdict["pass"] and verdict["state"] == "landed":
            print(f"post-checks: the landing verdict stands — {verdict['line'][:120]}")
            return
        if verdict["outstanding"] == 0 and verdict["failing"] not in ("[]", ""):
            raise Signal("post-checks", f"the merge commit's checks stand red: "
                                        f"failing={verdict['failing']}\n{verdict['line']}")
        if time.monotonic() > deadline:
            raise Signal("post-checks", f"no landing verdict within "
                                        f"{settle_timeout}s; the last verdict "
                                        f"stands as the evidence:\n{verdict['line']}")
        time.sleep(poll)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="landing-run",
        description="Land a PR (and, in release form, cut its release) "
                    "as one scripted procedure that signals at the "
                    "first failed check.")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--release",
                        help="The release version (X.Y.Z) the landing cuts.")
    parser.add_argument("--notes-file",
                        help="The release notes file (release form).")
    parser.add_argument("--root", default=".",
                        help="The tree the distribution list is read from "
                             "(release form; default: the working directory).")
    parser.add_argument("--gameright", default="gameright")
    parser.add_argument("--gh", default="gh")
    parser.add_argument("--pypi-base", default="https://pypi.org/pypi")
    parser.add_argument("--settle-timeout", type=int, default=1800,
                        help="Seconds a wait may run before it signals.")
    parser.add_argument("--poll", type=float, default=30.0,
                        help="Seconds between re-reads while waiting.")
    args = parser.parse_args(argv)
    if args.release and not args.notes_file:
        parser.error("--release requires --notes-file")

    try:
        with tempfile.TemporaryDirectory(prefix="landing-run-") as td:
            workdir = Path(td)
            merge_sha = land_pr(args.gh, args.gameright, args.repo, args.pr,
                                workdir, args.settle_timeout, args.poll)
            if args.release:
                release_steps(args.gh, args.gameright, args.repo, args.pr,
                              merge_sha, args.release, Path(args.root),
                              args.notes_file, workdir, args.settle_timeout,
                              args.poll, args.pypi_base)
    except Signal as sig:
        print(f"SIGNAL: step {sig.step} — {sig.evidence}")
        print("Nothing past this step was moved. The judgment "
              "residue is the desk's, woken by this signal.")
        return 1
    print(f"RESULT PASS pr={args.pr} merge={merge_sha}"
          + (f" release=v{args.release}" if args.release else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
