from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.githubadapter import AdapterConfig  # noqa: E402




NOW = 1_800_000_000.0


REPO = "ViraXVespa/GameRight"


CONFIG = AdapterConfig(repos=(REPO,))


SHA = "abc1234def"


SHA2 = "999888777aaa"


GREEN_RUNS = [
    {"name": "tests", "status": "completed", "conclusion": "success", "suite": 55},
    {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
]


RED_RUNS = [
    {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
    {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
]


SUITES = [{"id": 55, "status": "completed", "expected": 2}]


def checks_facts(runs, suites):
    def read(repo, sha):
        return runs, suites
    return read


def pr_payload(action, *, number=11, sha=SHA, state="open", merged=False,
               merged_at=None, mergeable_state="clean", mergeable=True,
               draft=False):
    return {
        "action": action,
        "repository": {"full_name": REPO},
        "pull_request": {
            "number": number,
            "title": "A fixture PR",
            "state": state,
            "merged": merged,
            "merged_at": merged_at,
            "merge_commit_sha": "fff000eee" if merged else None,
            "mergeable_state": mergeable_state,
            "mergeable": mergeable,
            "draft": draft,
            "created_at": "2026-12-17T04:30:00Z",
            "updated_at": "2026-12-17T05:20:00Z",
            "head": {"sha": sha, "ref": "seat/fixture"},
            "body": "the body",
            "html_url": f"https://github.com/{REPO}/pull/{number}",
        },
    }


def check_run_payload(*, sha=SHA, number=11):
    return {
        "action": "completed",
        "repository": {"full_name": REPO},
        "check_run": {
            "id": 101,
            "name": "tests",
            "head_sha": sha,
            "status": "completed",
            "conclusion": "success",
            "completed_at": "2026-12-17T05:20:00Z",
            "check_suite": {"id": 55},
            "pull_requests": [{
                "number": number,
                "head": {"ref": "seat/fixture", "sha": sha},
                "base": {"ref": "main", "sha": "0000000aaa"},
            }],
            "html_url": f"https://github.com/{REPO}/runs/101",
        },
    }


def issue_payload(action, *, number=30, state="open"):
    return {
        "action": action,
        "repository": {"full_name": REPO},
        "issue": {
            "number": number,
            "title": "A fixture issue",
            "state": state,
            "labels": [],
            "created_at": "2026-12-17T04:00:00Z",
            "updated_at": "2026-12-17T06:00:00Z",
            "closed_at": "2026-12-17T06:00:00Z" if state == "closed" else None,
            "html_url": f"https://github.com/{REPO}/issues/{number}",
        },
    }
