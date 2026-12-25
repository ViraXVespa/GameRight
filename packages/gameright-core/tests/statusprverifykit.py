import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, mcp, statusprverify




T0 = "2026-12-15T10:00:00Z"


T1 = "2026-12-15T10:05:00Z"


def run(name, status="completed", conclusion="success", started=T0, **extra):
    fact = {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started,
        "head_sha": "abc123",
    }
    fact.update(extra)
    return fact


def checks(*runs):
    return {"total_count": len(runs), "check_runs": list(runs)}


def pr(**overrides):
    fact = {
        "state": "open",
        "merged_at": None,
        "merge_commit_sha": None,
        "mergeable_state": "clean",
        "mergeable": True,
        "draft": False,
        "head": {"sha": "abc123", "ref": "work/x"},
    }
    fact.update(overrides)
    return fact


def judge(checks_payload, pr_payload=None, issue_payload=None):
    return statusprverify.judge(checks_payload, pr_payload, issue_payload)
