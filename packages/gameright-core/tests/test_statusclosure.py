"""The closure sweep (issue #638): the close-time
outstanding-items enumeration over a fixture board.

Every case runs against FakeBoard — an in-memory
`gh` behind the family's seam (the claim act's
fixture shape) — so no test touches a live board.
The acceptance cases stand by name: a clean close
(the empty sweep), a close with open linked issues,
a close with carved-out limitations; beside them the
declared un-ingested set and un-presented case, the
landed and settled links that are not outstanding,
the cross-referenced link, the unread sources that
leave the sweep unverified, and the registration.
"""
import io
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statusclosure
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusclosure import run_closure_sweep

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


class SweepCase(unittest.TestCase):
    def setUp(self):
        self.board = FakeBoard()
        patcher = mock.patch.object(found, "_gh", self.board)
        patcher.start()
        self.addCleanup(patcher.stop)

    def sweep(self, number=638):
        return run_closure_sweep(REPO, number, now=NOW)

    def test_clean_close_empty_sweep(self):
        self.board.add_issue(638, body="A tidy piece of work.")
        found_ = self.sweep()
        self.assertEqual(found_.status, "PASS")
        self.assertEqual(found_.fields["state"], "clean")
        self.assertEqual(found_.fields["outstanding"], 0)
        self.assertTrue(any(
            "A close from here is a clean close" in line
            for line in found_.lines
        ))

    def test_open_linked_issue_names_the_waiver(self):
        self.board.add_issue(
            638, body="The remainder stands in #512.")
        self.board.add_linked(512, title="the remainder",
                              state="open")
        found_ = self.sweep()
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["state"], "outstanding")
        self.assertEqual(found_.fields["linked_issues"], 1)
        self.assertTrue(any(
            "linked issue #512 · the remainder stands open" in line
            for line in found_.lines
        ))
        self.assertTrue(any(
            "is a WAIVER, named as such" in line
            for line in found_.lines
        ))

    def test_cross_referenced_open_issue_is_outstanding(self):
        self.board.add_issue(638, body="No links of its own.")
        self.board.timelines[638] = [511]
        self.board.add_linked(511, title="the blocker", state="open")
        found_ = self.sweep()
        self.assertEqual(found_.fields["linked_issues"], 1)
        self.assertEqual(found_.fields["state"], "outstanding")

    def test_open_pr_outstanding_merged_pr_landed(self):
        self.board.add_issue(
            638, body="Builds in #520 and #521; tidy-up in #522.")
        self.board.add_linked(520, title="the build", state="open",
                              pr=True)
        self.board.add_linked(521, title="the landing",
                              state="closed", pr=True, merged=True)
        self.board.add_linked(522, title="the tidy-up",
                              state="closed")
        found_ = self.sweep()
        self.assertEqual(found_.fields["linked_prs"], 1)
        self.assertEqual(found_.fields["landed"], 1)
        self.assertEqual(found_.fields["outstanding"], 1)

    def test_carved_out_limitation_is_outstanding(self):
        self.board.add_issue(638, body="The work.", comments=[
            comment("Ten store instances are carved out as "
                    "documented limitations for this close."),
        ])
        found_ = self.sweep()
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["limitations"], 1)
        self.assertTrue(any(
            "a carved-out limitation stands declared in a "
            "comment by vira at 2026-12-14" in line
            for line in found_.lines
        ))
        self.assertTrue(any(
            "is a WAIVER, named as such" in line
            for line in found_.lines
        ))

    def test_declared_un_ingested_and_un_presented(self):
        self.board.add_issue(
            638,
            body="Lands with the 28-subject ingest outstanding.\n"
                 "The mesh cases were not presented in the demo.",
        )
        found_ = self.sweep()
        self.assertEqual(found_.fields["un_ingested"], 1)
        self.assertEqual(found_.fields["un_presented"], 1)
        self.assertEqual(found_.fields["state"], "outstanding")

    def test_a_mention_declares_nothing(self):
        self.board.add_issue(
            638,
            body="Spec: enumerate open linked issues, un-ingested "
                 "sets, un-presented cases, carved-out limitations.",
        )
        found_ = self.sweep()
        self.assertEqual(found_.fields["state"], "clean")
        self.assertEqual(found_.fields["outstanding"], 0)

    def test_negated_limitation_declares_nothing(self):
        self.board.add_issue(
            638, body="Verified whole: no limitations stand.")
        found_ = self.sweep()
        self.assertEqual(found_.fields["state"], "clean")
        self.assertEqual(found_.fields["limitations"], 0)

    def test_unread_issue_is_unverified(self):
        self.board.add_issue(638)
        self.board.fail.add("view")
        found_ = self.sweep()
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["state"], "unverified")

    def test_unread_linked_item_is_a_gap_not_a_pass(self):
        self.board.add_issue(638, body="See #599 for the rest.")
        found_ = self.sweep()
        self.assertEqual(found_.fields["state"], "unverified")
        self.assertEqual(found_.fields["gaps"], 1)
        self.assertTrue(any(
            "#599" in line and "could not read" in line
            for line in found_.lines
        ))

    def test_handler_refuses_an_unnamed_target(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "closure-sweep")
        out = Reporter(io.StringIO())
        ctx = Context(command, SimpleNamespace(repo="", issue=0),
                      out, registry)
        status, fields = statusclosure.closure_sweep(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-repo")
        self.assertTrue(any(
            "never guessed" in line for line in out.buffered
        ))

    def test_registration_classification_and_about(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "closure-sweep")
        self.assertEqual(mcp.ACCESS["status closure-sweep"], "read")
        about = registry.get("status", "about")
        out = Reporter(io.StringIO())
        ctx = Context(about, SimpleNamespace(), out, registry)
        definitions.about(ctx)
        # The contract budget's numbers, copied as literals: 44
        # lines / 14504 bytes since pr-verify's derived
        # form raised the byte number by its measured
        # remainder (issue #1812); 14336 bytes before it,
        # since the seat-span pair's
        # entries raised the line number (issue #1480); 42
        # since record-append's entry
        # raised the line number on the tree merged with
        # gate-check (issues #1049 and #1043; gate-check's
        # entry raised it to 41 on its combined tree;
        # source-check's and landing-receipt's entries
        # raised the numbers before, issues #1042
        # and #1041; the Status Update flow's populate
        # and generate entries raised them before, issue #961;
        # figures-check's entry before that, issue #1046;
        # the raises are
        # recorded in the about_lines ledger in statuspacket/about.py).
        self.assertLessEqual(len(out.buffered), 44)
        self.assertLessEqual(
            sum(len(l.encode("utf-8")) + 1 for l in out.buffered),
            14504,
        )
        self.assertTrue(any(
            "closure-sweep" in line for line in out.buffered
        ))


if __name__ == "__main__":
    unittest.main()
