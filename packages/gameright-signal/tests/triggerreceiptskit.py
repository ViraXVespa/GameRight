from __future__ import annotations
import hashlib
import hmac
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





SECRET = "hook-secret"


REPO = "ViraXVespa/GameRight"


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(
        SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()


def issue_opened_body() -> bytes:
    return json.dumps({
        "action": "opened",
        "repository": {"full_name": REPO},
        "issue": {"number": 5, "title": "a thing",
                  "created_at": "2026-12-18T10:00:00Z",
                  "updated_at": "2026-12-18T10:00:00Z",
                  "labels": [], "assignees": []},
    }).encode("utf-8")


def check_run_body() -> bytes:
    return json.dumps({
        "action": "completed",
        "repository": {"full_name": REPO},
        "check_run": {
            "id": 101, "name": "tests", "head_sha": "abc1234def",
            "status": "completed", "conclusion": "failure",
            "completed_at": "2026-12-18T10:05:00Z",
            "check_suite": {"id": 55},
            "pull_requests": [{
                "number": 11,
                "head": {"ref": "seat/fixture", "sha": "abc1234def"},
                "base": {"ref": "main", "sha": "0000000aaa"},
            }],
        },
    }).encode("utf-8")
