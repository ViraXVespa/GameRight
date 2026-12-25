"""The native-milestone layer (#836): the pure plan over a board
read, and the `milestones` adoption act against a stateful fake
board — creates, renames, assignments from roadmap ties, the
findings the derivation only names, and the read-back the
verdict stands on. The gh side is injected at the same seams
the drift tests use (found._gh, roadmap._gh_on_path), so no
test touches the network.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import build_roadmap






SOURCE = """\
milestones:
  M1: Core
  M2: Later

items:
  - id: claimed-piece
    title: Claimed piece
    milestone: M1
    issue: 11
    status: in-progress
  - id: done-piece
    title: Done piece
    milestone: M1
    issue: 12
    status: done
  - id: pen-piece
    title: Pen piece
    issue: 13
"""


def board_issue(state="OPEN", labels=(), title="", milestone=None):
    return {"state": state, "labels": list(labels), "title": title,
            "milestone": milestone}


class FakeBoard:
    """A stateful fake `gh`: issue reads from the board, the
    milestones API over the same board, writes applied to it —
    so the adoption's read-back judges the state the writes
    actually left."""

    def __init__(self, issues=None, milestones=None, fail_milestone_read=False):
        self.issues = {n: dict(r) for n, r in (issues or {}).items()}
        self.milestones = [dict(m) for m in (milestones or [])]
        self.fail_milestone_read = fail_milestone_read
        self.writes = []

    def _issue_json(self, num):
        rec = self.issues[num]
        return {
            "number": num, "state": rec["state"],
            "labels": [{"name": n} for n in rec.get("labels", ())],
            "title": rec.get("title", ""),
            "milestone": (
                {"title": rec["milestone"]} if rec.get("milestone") else None
            ),
        }

    def __call__(self, *args):
        if args[:2] == ("issue", "list"):
            if "--label" in args:
                label = args[args.index("--label") + 1]
                return json.dumps([
                    self._issue_json(n) for n in sorted(self.issues)
                    if label in self.issues[n].get("labels", ())
                ])
            return json.dumps(
                [self._issue_json(n) for n in sorted(self.issues)]
            )
        if args[:2] == ("issue", "view"):
            num = int(args[2])
            return (
                json.dumps(self._issue_json(num))
                if num in self.issues else None
            )
        if args and args[0] == "api":
            return self._api(args)
        raise AssertionError(f"unexpected gh call: {args}")

    def _api(self, args):
        path = args[1]
        if path.endswith("/milestones?state=all&per_page=100"):
            if self.fail_milestone_read:
                return None
            return json.dumps(self.milestones)
        fields = {}
        method = "GET"
        i = 2
        while i < len(args):
            if args[i] == "-X":
                method = args[i + 1]
                i += 2
            elif args[i] in ("-f", "-F"):
                key, _, value = args[i + 1].partition("=")
                fields[key] = value
                i += 2
            else:
                i += 1
        self.writes.append((method, path, fields))
        if path.endswith("/milestones"):
            number = max(
                [m["number"] for m in self.milestones], default=0
            ) + 1
            made = {"number": number, "title": fields["title"],
                    "state": "open"}
            self.milestones.append(made)
            return json.dumps(made)
        if "/milestones/" in path:
            number = int(path.rsplit("/", 1)[1])
            for ms in self.milestones:
                if ms["number"] == number:
                    ms["title"] = fields["title"]
                    return json.dumps(ms)
            return None
        if "/issues/" in path:
            num = int(path.rsplit("/", 1)[1])
            target = int(fields["milestone"])
            title = next(
                m["title"] for m in self.milestones
                if m["number"] == target
            )
            self.issues[num]["milestone"] = title
            return json.dumps(self._issue_json(num))
        raise AssertionError(f"unexpected api call: {args}")


class MilestonesCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        path = self.root / "design" / "roadmap.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(SOURCE.encode("utf-8"))

    def tearDown(self):
        self._tmp.cleanup()

    def run_action(self, gh, action="milestones", **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return build_roadmap(self.root, action, opts)

    def clean_board(self):
        return FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
            milestones=[
                {"number": 1, "title": "M1: Core", "state": "open"},
                {"number": 2, "title": "M2: Later", "state": "open"},
            ],
        )
