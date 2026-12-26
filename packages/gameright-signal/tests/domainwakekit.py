from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


REPO = "ViraXVespa/GameRight"


DESK = "GameRight"


SEAT = "gr-seat-a"


def _issue(number=1855, title="the wake surface", labels=()):
    return {
        "number": number, "title": title, "state": "open",
        "milestone": {"title": "Signaling"},
        "labels": [{"name": name} for name in labels],
        "html_url": f"https://github.com/{REPO}/issues/{number}",
        "created_at": "2026-12-22T08:00:00Z",
        "updated_at": "2026-12-22T08:00:00Z",
        "closed_at": None,
    }


def _payload(action, **kw):
    return {"action": action, "repository": {"full_name": REPO}, **kw}


def _pr(number=1859, branch="grok/1845-db-read", author="ViraXVespa",
        head_repo=REPO):
    return {
        "number": number, "title": "an outside surface's PR",
        "state": "open", "merged": False, "merged_at": None,
        "head": {"sha": "abc1234", "ref": branch,
                 "repo": {"full_name": head_repo}},
        "user": {"login": author}, "draft": False,
        "html_url": f"https://github.com/{REPO}/pull/{number}",
        "created_at": "2026-12-22T08:00:00Z",
        "updated_at": "2026-12-22T08:05:00Z",
    }
