from __future__ import annotations
import json
import time
import tomllib
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .reads import Signal, _created_at, _gh_json, _run, _verdict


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
