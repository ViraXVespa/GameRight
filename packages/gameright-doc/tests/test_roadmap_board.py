from roadmapkit import *  # noqa: F401,F403
import json
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    readme_block,
    roadmap_doc,
    roadmap_problems,
    Item,
    _Refused,
)
from roadmapkit import ComposedGh, README, TreeCase, clean_gh, composed_payload


# ---------------------------------------------------------------------------
# #119: the `issue:` field, issue links in reports, and the read-only
# GitHub drift read (the `issues` action). The drift tests inject
# fixture gh output by patching the seams (_gh, which lives in
# gameright.core.found since #288 / _git / _gh_on_path) — the
# patch-the-seam precedent from the godot gates' tests — so no
# test ever touches the network.
# ---------------------------------------------------------------------------


ISSUES_SOURCE = """\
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


class ComposedReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)
        self.write("README.md", README)

    def run_capture(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        opts.setdefault(
            "board_records_out", str(self.root / "snap.json")
        )
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("capture", **opts)

    def test_capture_writes_the_snapshot_in_one_request(self):
        gh = ComposedGh(composed_payload())
        found = self.run_capture(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["captured"], 1)
        self.assertEqual(found.fields["requests"], 1)
        self.assertEqual(found.fields["form"], "scoped")
        self.assertEqual(len(gh.calls), 1)
        self.assertEqual(gh.calls[0][:2], ("api", "graphql"))
        snap = json.loads(
            (self.root / "snap.json").read_text(encoding="utf-8")
        )
        self.assertEqual(sorted(snap["records"]), ["11", "12", "13"])
        self.assertEqual(
            snap["closing_prs"], {"12": [50, ["packages/x.py"]]}
        )
        self.assertEqual(sorted(snap["evidence"]), ["11", "12", "13"])

    def test_render_derives_from_one_request(self):
        gh = ComposedGh(composed_payload())
        found = self.run_render(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(gh.calls), 1)
        self.assertTrue(
            any(
                line.startswith("board read in one scoped request")
                for line in found.lines
            ),
            found.lines,
        )

    def test_an_outgrown_scope_falls_back_to_the_standing_read(self):
        payload = composed_payload()
        payload["data"]["repository"]["g0"]["pageInfo"] = {
            "hasNextPage": True
        }
        gh = ComposedGh(payload, standing=clean_gh())
        found = self.run_render(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        graphql = [c for c in gh.calls if c[:2] == ("api", "graphql")]
        self.assertEqual(len(graphql), 1)
        self.assertTrue(
            any(
                "standing many-request form" in line
                and "outgrew" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_a_cited_issue_the_board_lacks_degrades(self):
        payload = composed_payload()
        payload["data"]["repository"]["i13"] = None
        payload["errors"] = [
            {
                "path": ["repository", "i13"],
                "message": "Could not resolve to an Issue.",
            }
        ]
        gh = ComposedGh(payload)
        found = self.run_render(gh)
        self.assertTrue(
            any("could not be read" in line for line in found.lines),
            found.lines,
        )


class IssueFieldTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def test_issue_field_parses(self):
        rm = parse_roadmap(ISSUES_SOURCE)
        self.assertEqual(rm.item_by_id("claimed-piece").issue, "11")
        self.assertEqual(rm.item_by_id("pen-piece").issue, "13")

    def test_bad_issue_value_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    issue: abc\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(any("`issue:` is 'abc'" in p for p in problems), problems)

    def test_zero_issue_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    issue: 0\n"
        )
        self.assertTrue(any("`issue:`" in p for p in roadmap_problems(rm)))

    def test_duplicate_issue_numbers_are_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: a\n    title: A\n    milestone: M1\n    issue: 7\n"
            "  - id: b\n    title: B\n    milestone: M1\n    issue: 7\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(any("also named by item a" in p for p in problems), problems)

    def test_add_with_issue_writes_the_field(self):
        found = self.roadmap(
            "add", id="new-piece", title="New piece", milestone="M2", issue="42"
        )
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertIn("    milestone: M2\n    issue: 42\n    status: planned", text)
        self.assertEqual(parse_roadmap(text).item_by_id("new-piece").issue, "42")

    def test_add_refuses_malformed_issue_and_writes_nothing(self):
        before = self.source_text()
        found = self.roadmap(
            "add", id="new-piece", title="New piece", milestone="M2", issue="4x"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("--issue is '4x'", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_add_refuses_an_issue_already_named(self):
        before = self.source_text()
        found = self.roadmap(
            "add", id="new-piece", title="New piece", milestone="M2", issue="11"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("already named by another item", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_set_adds_and_clears_issue(self):
        found = self.roadmap("set", id="claimed-piece", issue="99")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            parse_roadmap(self.source_text()).item_by_id("claimed-piece").issue, "99"
        )
        found = self.roadmap("set", id="claimed-piece", issue="")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            parse_roadmap(self.source_text()).item_by_id("claimed-piece").issue, ""
        )

    def test_set_refuses_malformed_and_duplicate_issue(self):
        before = self.source_text()
        found = self.roadmap("set", id="claimed-piece", issue="-3")
        self.assertEqual(found.status, "FAIL")
        found = self.roadmap("set", id="claimed-piece", issue="12")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("already named by item done-piece", found.lines[0])
        self.assertEqual(self.source_text(), before)


class IssueReportTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)
        self.write("README.md", README)

    def test_remains_line_shows_the_issue_completed_does_not(self):
        doc = roadmap_doc(parse_roadmap(ISSUES_SOURCE))
        self.assertIn("`claimed-piece`, #11", doc)
        self.assertIn("`pen-piece`, #13", doc)
        done_section = doc.split("## Completed", 1)[1]
        self.assertNotIn("#12", done_section)

    def test_readme_block_and_badge_stay_clean(self):
        rm = parse_roadmap(ISSUES_SOURCE)
        self.assertNotIn("#11", readme_block(rm))
        self.assertNotIn("#11", badge_text(rm))

    def test_list_shows_the_issue(self):
        found = self.roadmap("list", all=True)
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("claimed-piece — Claimed piece (in-progress) — #11", text)
        self.assertIn("pen-piece — Pen piece (planned) — #13", text)

    def test_show_shows_the_issue(self):
        found = self.roadmap("show", id="claimed-piece")
        self.assertEqual(found.status, "PASS")
        self.assertIn("issue: #11", found.lines)
