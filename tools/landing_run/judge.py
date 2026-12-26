from __future__ import annotations
import time
from pathlib import Path
from .reads import Signal, _fetch_reads, _gh_json, _run, _verdict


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
