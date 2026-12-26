from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))





DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


REPO = "ViraXVespa/GameRight"


def _issue(number=1765, title="the write side", state="open", labels=()):
    return {
        "number": number, "title": title, "state": state,
        "milestone": {"title": "Signaling"},
        "labels": [{"name": name} for name in labels],
        "html_url": f"https://github.com/{REPO}/issues/{number}",
        "created_at": "2026-12-22T08:00:00Z",
        "updated_at": "2026-12-22T08:00:00Z",
        "closed_at": "2026-12-22T09:00:00Z" if state == "closed" else None,
    }


def _payload(action, **kw):
    return {"action": action, "repository": {"full_name": REPO}, **kw}
