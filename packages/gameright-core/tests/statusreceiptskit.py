import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock
from gameright.core import definitions, found, mcp, statusreceipts






SINCE = datetime(2026, 12, 13, 20, 0, 0, tzinfo=timezone.utc)


UNTIL = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)


NOW = datetime(2026, 12, 13, 22, 30, 0, tzinfo=timezone.utc)


REPO = "acme/widgets"


def at(hour, minute=0, second=0):
    return datetime(2026, 12, 13, hour, minute, second, tzinfo=timezone.utc)


def merge(number, when, title=None):
    return {
        "number": number,
        "title": title if title is not None else f"Work {number}",
        "merged_at": when,
    }


def board_of(*entries):
    return {"merges": {entry["number"]: entry for entry in entries}}


def probe_from(kinds):
    def probe(repo, number):
        kind = kinds.get(number, "absent")
        if kind == "merged":
            return "merged", merge(number, at(21, 15))
        return kind, None

    return probe


class FakeGh:
    """The seams' fixture: the merged-PR list per repo (a
    repo mapped to None answers None, as a failed read
    does) plus the `gh api` probes per URL path; a path
    outside the map answers None, as a 404 does."""

    def __init__(self, prs=None, api=None):
        self.prs = prs or {}
        self.api = api or {}

    def __call__(self, *args):
        if args[0] == "api":
            if args[1] not in self.api:
                return None
            return json.dumps(self.api[args[1]])
        repo = args[args.index("--repo") + 1]
        data = self.prs.get(repo, [])
        if data is None:
            return None
        return json.dumps(data)


def pr_record(number, when, title=None):
    return {
        "number": number,
        "title": title if title is not None else f"Work {number}",
        "mergedAt": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statusreceipts.board, "_gh_on_path", lambda: True),
    )
