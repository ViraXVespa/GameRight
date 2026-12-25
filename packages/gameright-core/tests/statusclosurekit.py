import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







REPO = "acme/widgets"


NOW = datetime(2026, 12, 15, 9, 0, 0, tzinfo=timezone.utc)


def comment(body, login="vira", at="2026-12-14T10:00:00Z"):
    return {"body": body, "author": {"login": login},
            "createdAt": at}


class FakeBoard:
    """An in-memory board behind the `gh` seam: the
    issue view, the timeline's cross-references, and
    one API read per linked number."""

    def __init__(self):
        self.issues = {}
        self.linked = {}
        self.timelines = {}
        self.fail = set()

    def add_issue(self, number, body="", comments=(), state="OPEN"):
        self.issues[number] = {
            "title": f"issue {number}", "body": body,
            "state": state,
            "comments": [dict(c) for c in comments],
            "labels": [],
        }

    def add_linked(self, number, title="linked", state="closed",
                   pr=False, merged=False):
        record = {"title": title, "state": state}
        if pr:
            record["pull_request"] = {
                "merged_at": "2026-12-14T11:00:00Z" if merged else None
            }
        self.linked[number] = record

    def __call__(self, *args):
        if args[0] == "issue":
            if "view" in self.fail:
                return None
            return json.dumps(self.issues[int(args[2])])
        path = args[1]
        number = int(path.split("issues/")[1].split("/")[0])
        if "/timeline" in path:
            if "timeline" in self.fail:
                return None
            return json.dumps([
                {"event": "cross-referenced",
                 "source": {"issue": {"number": n}}}
                for n in self.timelines.get(number, [])
            ])
        record = self.linked.get(number)
        return None if record is None else json.dumps(record)
