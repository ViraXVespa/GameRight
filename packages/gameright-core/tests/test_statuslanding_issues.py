from statuslandingkit import *  # noqa: F401,F403
import unittest
from gameright.core.statuslanding import parse_declaration, run_landing_check
from statuslandingkit import NOW, ROADMAP, SCRIPTS, declaration, make_tree, script_run, write_files


class IssueCoverageTests(unittest.TestCase):
    """The issue-coverage read (issue #722) over fixture
    trees: the roadmap is a text fixture in the written
    block style; only the declared checks run."""

    def setUp(self):
        self.tmp, self.root = make_tree(SCRIPTS)
        self.addCleanup(self.tmp.cleanup)
        self.config = self.root / "landing.yaml"

    def run_gate(self, roadmap: str | None, issue: int | None):
        files = {}
        if roadmap is not None:
            files["design/roadmap.yaml"] = roadmap
        write_files(self.root, files)
        self.config.write_text(
            declaration(
                [("one", script_run(self.root, "ok.py"), "Fix one.", None)]
            ),
            encoding="utf-8",
        )
        return run_landing_check(
            self.config, self.root, now=NOW, issue=issue
        )

    def test_a_field_cited_issue_is_covered_and_the_verdict_stands(self):
        found, detail = self.run_gate(ROADMAP, 41)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue"], 41)
        self.assertEqual(found.fields["issue_coverage"], "covered")
        text = "\n".join(found.lines)
        self.assertIn(
            "issue coverage: covered — roadmap item alpha-build "
            "cites issue #41 in its issue: field with stored "
            "status in-progress",
            text,
        )
        self.assertEqual(detail["issue_coverage"]["via"], "field")

    def test_a_prose_cited_issue_is_covered(self):
        found, detail = self.run_gate(ROADMAP, 46)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "covered")
        self.assertEqual(detail["issue_coverage"]["item"], "delta-build")
        self.assertEqual(detail["issue_coverage"]["via"], "prose")
        self.assertIn(
            "an also-cites clause in its prose",
            "\n".join(found.lines),
        )

    def test_a_planned_citation_disagrees_with_a_landing_build(self):
        found, _detail = self.run_gate(ROADMAP, 42)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "clear")
        self.assertEqual(found.fields["issue_coverage"], "disagreeing")
        text = "\n".join(found.lines)
        self.assertIn(
            "roadmap item beta-build cites issue #42 with "
            "stored status planned",
            text,
        )
        self.assertIn("gameright doc roadmap set", text)

    def test_a_planned_prose_citation_also_disagrees(self):
        # beta-build also-cites #44 in its want and stands
        # planned: the derivation reads prose citations
        # into an item's state, so the disagreement rule
        # reads them too.
        found, detail = self.run_gate(ROADMAP, 44)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "disagreeing")
        self.assertEqual(detail["issue_coverage"]["item"], "beta-build")
        self.assertEqual(detail["issue_coverage"]["via"], "prose")

    def test_an_uncited_issue_is_uncovered_with_its_remedy(self):
        found, detail = self.run_gate(ROADMAP, 99)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "uncovered")
        self.assertEqual(detail["issue_coverage"]["items"], 4)
        text = "\n".join(found.lines)
        self.assertIn(
            "issue coverage: uncovered — issue #99 is cited "
            "by no item",
            text,
        )
        self.assertIn("cannot see an absence from both", text)
        self.assertIn("gameright doc roadmap add", text)
        self.assertIn("record the exemption", text)

    def test_no_roadmap_names_the_absent_read(self):
        found, _detail = self.run_gate(None, 41)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "absent")
        self.assertIn(
            "no roadmap stands at design/roadmap.yaml",
            "\n".join(found.lines),
        )

    def test_a_drifted_roadmap_is_named_unread_never_guessed(self):
        found, _detail = self.run_gate("items:\n  just-a-scalar\n", 41)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issue_coverage"], "unread")
        text = "\n".join(found.lines)
        self.assertIn("design/roadmap.yaml could not be read", text)
        self.assertIn("not an item entry", text)
        self.assertIn("nothing is guessed from it", text)

    def test_no_issue_named_runs_no_issue_read(self):
        found, detail = self.run_gate(ROADMAP, None)
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("issue_coverage", found.fields)
        self.assertNotIn("issue coverage", "\n".join(found.lines))
        self.assertIsNone(detail["issue_coverage"])

    def test_the_field_citation_is_the_tie_over_a_prose_citation(self):
        roadmap = (
            "items:\n"
            "  - id: prose-first\n"
            "    title: Prose first\n"
            "    status: in-progress\n"
            "    want: >-\n"
            "      It also cites #50 in passing.\n"
            "  - id: field-second\n"
            "    title: Field second\n"
            "    issue: 50\n"
            "    status: planned\n"
        )
        found, detail = self.run_gate(roadmap, 50)
        self.assertEqual(found.fields["issue_coverage"], "disagreeing")
        self.assertEqual(detail["issue_coverage"]["item"], "field-second")
        self.assertEqual(detail["issue_coverage"]["via"], "field")

    def test_a_miss_still_carries_the_issue_coverage_line(self):
        write_files(self.root, {"design/roadmap.yaml": ROADMAP})
        self.config.write_text(
            declaration(
                [("bad", script_run(self.root, "bad.py"), "Fix it.", None)]
            ),
            encoding="utf-8",
        )
        found, _detail = run_landing_check(
            self.config, self.root, now=NOW, issue=99
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "missed")
        self.assertIn(
            "issue coverage: uncovered", "\n".join(found.lines)
        )
