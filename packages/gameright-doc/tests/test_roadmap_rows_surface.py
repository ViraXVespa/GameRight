from rowskit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import tree_path
from unittest import mock
from gameright.core import found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from roadmapkit import FakeGh, TreeCase, gh_issue
from labelskit import M1, SweepGh
from rowskit import CODEMAP, DRIFT_SOURCE, ROWS_SOURCE, RowsGh, rows_gh, view


class RowSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ROWS_SOURCE)
        self.write("design/code-map.md", CODEMAP)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_triage_by_row_names_kinds(self):
        found = self.run_action("list", rows_gh(), triage="row")
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("row: alpha (1)", text)
        self.assertIn("row: beta (2)", text)
        self.assertIn("row: gamma-delta (1)", text)
        self.assertIn("row: (none) (1)", text)
        self.assertIn("measured-piece — Measured piece (done) — #41"
                      " — measured", text)
        self.assertIn("predicted-piece — Predicted piece (planned)"
                      " — #42 — predicted", text)
        self.assertIn("comment-piece — Comment piece (planned)"
                      " — #43 — predicted", text)

    def test_show_names_row_kind_and_satellites(self):
        shown = self.run_action("show", rows_gh(), id="measured-piece")
        text = "\n".join(shown.lines)
        self.assertIn("row: alpha (measured)", text)
        self.assertIn("row satellites: beta", text)
        shown = self.run_action("show", rows_gh(), id="predicted-piece")
        text = "\n".join(shown.lines)
        self.assertIn("row: beta (predicted)", text)
        self.assertIn("row satellites: alpha", text)
        shown = self.run_action("show", rows_gh(), id="none-piece")
        self.assertIn("row: (none", "\n".join(shown.lines))

    def test_triage_by_state_carries_the_row_suffix(self):
        found = self.run_action("list", rows_gh(), triage="state")
        text = "\n".join(found.lines)
        self.assertIn("— row: alpha (measured)", text)
        self.assertIn("— row: beta (predicted)", text)

    def test_no_codemap_degrades_the_axis_by_name(self):
        tree_path(self.root, "design/code-map.md").unlink()
        found = self.run_action("list", rows_gh(), triage="row")
        text = "\n".join(found.lines)
        self.assertIn("row: (none) (5)", text)
        self.assertIn(
            "area axis UNMEASURED: no design/code-map.md in this "
            "tree — rows not derived",
            text,
        )

    def test_failed_pr_read_degrades_to_predicted_only_by_name(self):
        gh = FakeGh(
            labelled={M1: rows_gh().labelled[M1]},
            views=rows_gh().views,
        )
        found = self.run_action("list", gh, triage="row")
        text = "\n".join(found.lines)
        self.assertIn(
            "row measurement UNMEASURED: the merged-PR read did "
            "not run — rows are predicted-only",
            text,
        )
        self.assertIn("row: beta (2)", text)


class RowDriftReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DRIFT_SOURCE)
        self.write("design/code-map.md", CODEMAP)

    def drift_gh(self):
        board = [
            gh_issue(46, "CLOSED", [M1], "Contradicted"),
            gh_issue(47, "OPEN", [M1, "row:alpha"], "Disagreeing"),
            gh_issue(48, "OPEN", [M1, "row:alpha"], "Orphan label"),
            gh_issue(49, "OPEN", [M1], "Undeclared"),
            gh_issue(50, "OPEN", [M1, "row:beta"], "Tidy"),
        ]
        views = {
            46: view(state="CLOSED", body="Row (predicted): alpha"),
            47: view(body="Row (predicted): beta"),
            48: view(body="No record stands here."),
            49: view(body="Row (predicted): nowhere"),
            50: view(body="Row (predicted): beta"),
        }
        prs = [{
            "number": 502,
            "files": [
                {"path": "src/beta/x.py"}, {"path": "src/beta/y.py"},
                {"path": "src/alpha/z.py"},
            ],
            "closingIssuesReferences": [{"number": 46}],
        }]
        return RowsGh(
            labelled={M1: board}, views=views, prs=prs, sweep=[]
        )

    def test_row_miss_lines(self):
        found = self.run_issues(self.drift_gh())
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn(
            "issue #46's recorded row (predicted) alpha is "
            "contradicted by its closing PR #502's measured row "
            "beta — a derivation miss",
            text,
        )
        self.assertIn(
            "issue #47 carries row:alpha but its derivation "
            "record names beta",
            text,
        )
        self.assertIn(
            "issue #48 carries row:alpha but no derivation "
            "record stands",
            text,
        )
        self.assertIn(
            "issue #49's derivation record names row nowhere, "
            "which design/code-map.md does not declare",
            text,
        )
        self.assertNotIn("issue #50", text)


if __name__ == "__main__":
    unittest.main()
