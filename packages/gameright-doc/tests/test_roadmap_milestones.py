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
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import found as found_mod
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc import roadmap_milestones as rm_ms
from gameright.doc.roadmap import build_roadmap


class PlanTests(unittest.TestCase):
    GROUPS = [("M1", "Core"), ("M2", "Later")]

    def plan(self, board=(), claims=None, issues=None):
        return rm_ms.plan(
            self.GROUPS, "milestone",
            [rm_ms.BoardMilestone(*b) for b in board],
            claims or {}, issues or {},
        )

    def test_expected_title_carries_the_id(self):
        self.assertEqual(rm_ms.expected_title("P4", "The programme"), "P4: The programme")

    def test_agreeing_board_plans_nothing(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={11: ("claimed-piece", "M1")},
            issues={11: {"state": "OPEN", "milestone": "M1: Core"}},
        )
        self.assertEqual(p.acts, 0)
        self.assertEqual(p.findings, [])
        self.assertEqual(p.counterparts, {"M1": 1, "M2": 2})

    def test_missing_milestone_is_a_create(self):
        p = self.plan(board=[(1, "M1: Core", "open")])
        self.assertEqual(p.creates, [("M2", "M2: Later")])

    def test_stale_claimant_is_a_rename(self):
        p = self.plan(board=[(7, "M1: Old core", "open"), (2, "M2: Later", "open")])
        self.assertEqual(p.renames, [(7, "M1: Old core", "M1: Core")])
        self.assertEqual(p.creates, [])

    def test_bare_id_is_a_claimant(self):
        p = self.plan(board=[(7, "M1", "open"), (2, "M2: Later", "open")])
        self.assertEqual(p.renames, [(7, "M1", "M1: Core")])

    def test_longer_id_is_not_claimed_by_its_prefix(self):
        p = self.plan(board=[(7, "M11: Other", "open"), (2, "M2: Later", "open")])
        self.assertEqual(p.renames, [])
        self.assertEqual(p.creates, [("M1", "M1: Core")])
        self.assertTrue(any("M11: Other" in f for f in p.findings))

    def test_two_claimants_are_a_finding_not_an_act(self):
        p = self.plan(board=[
            (7, "M1: Old core", "open"), (8, "M1: Older core", "open"),
            (2, "M2: Later", "open"),
        ])
        self.assertEqual(p.renames, [])
        self.assertEqual(p.creates, [])
        self.assertTrue(any("all claim roadmap milestone M1" in f for f in p.findings))

    def test_unnamed_milestone_is_a_finding(self):
        p = self.plan(board=[
            (1, "M1: Core", "open"), (2, "M2: Later", "open"),
            (9, "Random", "open"),
        ])
        self.assertTrue(any("named by no roadmap milestone" in f for f in p.findings))

    def test_open_tied_issue_unassigned_is_an_assign(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={11: ("claimed-piece", "M1")},
            issues={11: {"state": "OPEN", "milestone": ""}},
        )
        self.assertEqual(p.assigns, [(11, "M1", "M1: Core")])

    def test_open_tied_issue_on_the_wrong_milestone_is_an_assign(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={11: ("claimed-piece", "M1")},
            issues={11: {"state": "OPEN", "milestone": "M2: Later"}},
        )
        self.assertEqual(p.assigns, [(11, "M1", "M1: Core")])

    def test_closed_tied_issue_is_history_not_an_assign(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={12: ("done-piece", "M1")},
            issues={12: {"state": "CLOSED", "milestone": ""}},
        )
        self.assertEqual(p.assigns, [])
        self.assertEqual(p.findings, [])

    def test_pen_cited_issue_with_assignment_is_a_finding(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={13: ("pen-piece", "")},
            issues={13: {"state": "OPEN", "milestone": "M1: Core"}},
        )
        self.assertEqual(p.assigns, [])
        self.assertTrue(any("holding pen" in f for f in p.findings))

    def test_uncited_issue_with_assignment_is_a_finding(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            issues={14: {"state": "OPEN", "milestone": "M1: Core"}},
        )
        self.assertTrue(any("no roadmap item claims it" in f for f in p.findings))

    def test_check_lines_name_the_adoption_as_remedy(self):
        p = self.plan(
            board=[(7, "M1: Old core", "open")],
            claims={11: ("claimed-piece", "M2")},
            issues={11: {"state": "OPEN", "milestone": ""}},
        )
        lines = rm_ms.check_lines(p, "milestone")
        text = "\n".join(lines)
        self.assertIn("has no GitHub milestone", text)
        self.assertIn("does not carry its derived title", text)
        self.assertIn("roadmap milestones` to assign it from the tie", text)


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


class AdoptionTests(MilestonesCase):
    def test_dry_run_plans_and_writes_nothing(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
        )
        found = self.run_action(board, dry_run=True)
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("create milestone 'M1: Core'", text)
        self.assertIn("create milestone 'M2: Later'", text)
        self.assertIn("assign issue #11 to milestone 'M1: Core'", text)
        self.assertEqual(board.writes, [])
        self.assertEqual(board.milestones, [])

    def test_apply_creates_and_assigns_then_reads_back(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
        )
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["created"], 2)
        self.assertEqual(found.fields["assigned"], 1)
        self.assertEqual(
            {m["title"] for m in board.milestones},
            {"M1: Core", "M2: Later"},
        )
        self.assertEqual(board.issues[11]["milestone"], "M1: Core")
        # The closed issue is history: no assignment act touched it.
        self.assertIsNone(board.issues[12]["milestone"])

    def test_second_run_is_idempotent(self):
        board = self.clean_board()
        board.issues[11]["milestone"] = "M1: Core"
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(board.writes, [])
        self.assertIn("already stands as the roadmap derives it",
                      "\n".join(found.lines))

    def test_apply_renames_a_stale_claimant(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
            milestones=[
                {"number": 7, "title": "M1: Old core", "state": "open"},
                {"number": 2, "title": "M2: Later", "state": "open"},
            ],
        )
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["renamed"], 1)
        self.assertEqual(found.fields["created"], 0)
        titles = {m["number"]: m["title"] for m in board.milestones}
        self.assertEqual(titles[7], "M1: Core")
        self.assertEqual(board.issues[11]["milestone"], "M1: Core")

    def test_unmatched_milestone_is_a_finding_not_an_act(self):
        board = self.clean_board()
        board.milestones.append(
            {"number": 9, "title": "Random", "state": "open"}
        )
        board.issues[11]["milestone"] = "M1: Core"
        board.issues[13]["milestone"] = "Random"
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS", found.lines)
        text = "\n".join(found.lines)
        self.assertIn("named by no roadmap milestone", text)
        self.assertIn("holding pen", text)
        # Neither finding was resolved by an act.
        self.assertEqual(board.issues[13]["milestone"], "Random")
        self.assertIn(
            {"number": 9, "title": "Random", "state": "open"},
            board.milestones,
        )

    def test_milestone_read_failure_is_info_and_writes_nothing(self):
        board = FakeBoard(
            issues={11: board_issue("OPEN", ["milestone:M1"], "Claimed")},
            fail_milestone_read=True,
        )
        found = self.run_action(board)
        self.assertEqual(found.status, "INFO")
        self.assertIn("nothing was written", "\n".join(found.lines))
        self.assertEqual(board.writes, [])


class DriftAxisTests(MilestonesCase):
    def test_issues_read_names_milestone_drift(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
        )
        found = self.run_action(board, action="issues")
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("roadmap milestone M1 has no GitHub milestone", text)
        self.assertIn("to assign it from the tie", text)

    def test_issues_read_degrades_when_milestones_unreadable(self):
        board = FakeBoard(
            issues={
                11: board_issue(
                    "OPEN", ["milestone:M1"], "Claimed",
                    milestone="M1: Core",
                ),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
            fail_milestone_read=True,
        )
        found = self.run_action(board, action="issues")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "the milestone field's agreement is not covered",
            "\n".join(found.lines),
        )


if __name__ == "__main__":
    unittest.main()
