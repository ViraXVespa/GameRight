"""Roadmap derived-row tests (#465 as re-keyed by the adoption
ruling, 2026-12-13): the area axis derives from the tree's
code-map and the cited issues' evidence — measured from a
closing PR's files, predicted from the row recorded on the
issue in the settled grammar (HQ, 2026-12-13) — and the
`issues` reconciliation reports the derivation misses.

The grammar fixtures are in the exact settled shape: the
record's first line `Row (predicted): <slug>`, a `Satellites:`
line where cross-row, the exception lines `Row: none —
door:<name>` / `Row: none — programme` / a miss reason, the
record standing in the issue BODY (born form) or in a single
migration derivation COMMENT, and the `row:` label riding as
a cache that must agree with the record.
"""
import sys
import unittest
from gameright.core.doclayout import tree_path
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import found as found_mod
from gameright.doc import codemap, roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
from gameright.doc import roadmap_rows

from test_roadmap import FakeGh, TreeCase, gh_issue
from test_roadmap_labels import M1, SweepGh


CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| Alpha — the alpha system | `src/alpha/` + `src/aone.py` |
| Beta | `src/beta/` |
| Gamma & delta | `src/gamma.py` |
"""

ROWS_SOURCE = """\
milestones:
  M1: Core

items:
  - id: measured-piece
    title: Measured piece
    milestone: M1
    issue: 41
    status: planned
  - id: predicted-piece
    title: Predicted piece
    milestone: M1
    issue: 42
    status: planned
  - id: comment-piece
    title: Comment piece
    milestone: M1
    issue: 43
    status: planned
  - id: none-piece
    title: None piece
    milestone: M1
    issue: 44
    status: planned
  - id: cache-piece
    title: Cache piece
    milestone: M1
    issue: 45
    status: planned
"""


def view(body="", comments=(), state="OPEN", labels=(), title=""):
    return {
        "number": 0, "state": state,
        "labels": [{"name": n} for n in labels], "title": title,
        "body": body,
        "comments": [{"body": c} for c in comments],
    }


def rows_gh(prs=None, extra_views=None, extra_board=()):
    """The board for ROWS_SOURCE: every cited issue on the
    milestone read; bodies/comments on the views; closing PRs
    on the merged-PR read."""
    board = [
        gh_issue(41, "CLOSED", [M1], "Measured"),
        gh_issue(42, "OPEN", [M1], "Predicted"),
        gh_issue(43, "OPEN", [M1], "Comment"),
        gh_issue(44, "OPEN", [M1], "None"),
        gh_issue(45, "OPEN", [M1, "row:beta"], "Cache"),
        *extra_board,
    ]
    views = {
        41: view(state="CLOSED"),
        42: view(
            body="Template prose first.\n"
                 "Row (predicted): beta\nSatellites: alpha\n",
        ),
        43: view(
            body="No record in the body.",
            comments=("Migration derivation.\nRow (predicted): gamma-delta",),
        ),
        44: view(body="Row: none — door:story-scenes"),
        45: view(body="Row (predicted): beta"),
    }
    views.update(extra_views or {})
    if prs is None:
        prs = [{
            "number": 501,
            "files": [
                {"path": "src/alpha/a.py"}, {"path": "src/alpha/b.py"},
                {"path": "src/beta/c.py"}, {"path": "docs/x.md"},
            ],
            "closingIssuesReferences": [{"number": 41}],
        }]
    return RowsGh(labelled={M1: board}, views=views, prs=prs, sweep=[])


class RowsGh(SweepGh):
    """SweepGh that also answers the merged-PR read the row
    axis measures from."""

    def __init__(self, *args, prs=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.prs = prs

    def __call__(self, *args):
        if args[:2] == ("pr", "list"):
            self.calls.append(args)
            if self.fail_lists:
                return None
            import json as _json
            return _json.dumps(self.prs or [])
        return super().__call__(*args)


class SlugTests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(roadmap_rows.slugify("Package shell"), "package-shell")
        self.assertEqual(
            roadmap_rows.slugify("Core store & flow"), "core-store-flow"
        )
        self.assertEqual(
            roadmap_rows.slugify("gameright-core — the CLI framework"),
            "gameright-core",
        )
        self.assertEqual(roadmap_rows.slugify("Gamma & delta"), "gamma-delta")


class PredictionGrammarTests(unittest.TestCase):
    """The settled grammar, both populations, satellites,
    both exception shapes and the free-text miss reason."""

    def test_body_population_record_after_prose(self):
        rec = roadmap_rows.parse_prediction(
            "Born under the revised template.\n"
            "Row (predicted): drivers\n"
        )
        self.assertEqual(rec.kind, "row")
        self.assertEqual(rec.slug, "drivers")

    def test_satellites_line(self):
        rec = roadmap_rows.parse_prediction(
            "Row (predicted): drivers\nSatellites: imaging, core-store-flow\n"
        )
        self.assertEqual(rec.slug, "drivers")
        self.assertEqual(rec.satellites, ("imaging", "core-store-flow"))

    def test_comment_population_via_find(self):
        rec = roadmap_rows.find_prediction(
            "A body with no record.",
            ["an unrelated comment",
             "Migration derivation.\nRow (predicted): imaging"],
        )
        self.assertEqual(rec.slug, "imaging")
        self.assertEqual(rec.source, "comment")

    def test_body_wins_over_comment(self):
        rec = roadmap_rows.find_prediction(
            "Row (predicted): drivers",
            ["Row (predicted): imaging"],
        )
        self.assertEqual(rec.slug, "drivers")
        self.assertEqual(rec.source, "body")

    def test_exception_door(self):
        # The door value is the routes.yaml door slug, as it
        # stands on the live board (2 open: door:story-scenes).
        rec = roadmap_rows.parse_prediction("Row: none — door:story-scenes")
        self.assertEqual(rec.kind, "none")
        self.assertEqual(rec.reason, "door:story-scenes")

    def test_the_migrated_comment_shape_verbatim(self):
        # DD #1697's migration derivation comment, verbatim —
        # the worked example HQ's conformance pin names: record
        # line, satellites line, a Basis paragraph, and the
        # pass footer that itself mentions the cache label
        # (which must not be mistaken for a second record).
        comment = (
            "Row (predicted): imaging\n"
            "Satellites: drivers\n"
            "\n"
            "Basis: Guide-vs-master deviation is keyreg's "
            "measurement (imaging/keyreg.py); the keeps the rule "
            "governs are the keyset loop's (Drivers).\n"
            "\n"
            "Door/row migration pass (#1769, 2026-12-13): this "
            "comment is the derivation record; the `row:imaging` "
            "label is its cache for board filtering. At PR time "
            "the measured row (from the diff) supersedes this "
            "prediction — a miss between them is reported, not "
            "hidden."
        )
        rec = roadmap_rows.find_prediction("", [comment])
        self.assertEqual(rec.kind, "row")
        self.assertEqual(rec.slug, "imaging")
        self.assertEqual(rec.satellites, ("drivers",))
        self.assertEqual(rec.source, "comment")

    def test_exception_programme(self):
        rec = roadmap_rows.parse_prediction("Row: none — programme")
        self.assertEqual(rec.kind, "none")
        self.assertEqual(rec.reason, "programme")

    def test_exception_miss_reason(self):
        rec = roadmap_rows.parse_prediction(
            "Row: none — spans every row; a human must split it"
        )
        self.assertEqual(rec.kind, "none")
        self.assertIn("spans every row", rec.reason)

    def test_no_record(self):
        self.assertIsNone(roadmap_rows.parse_prediction("just prose"))
        self.assertIsNone(roadmap_rows.parse_prediction(""))


class MeasuredTests(unittest.TestCase):
    def setUp(self):
        self.rows = codemap.parse_rows(CODEMAP)

    def test_majority_and_satellites(self):
        slug, sats = roadmap_rows.measured_row(
            ["src/alpha/a.py", "src/alpha/b.py", "src/beta/c.py",
             "docs/x.md"],
            self.rows,
        )
        self.assertEqual(slug, "alpha")
        self.assertEqual(sats, ("beta",))

    def test_unmapped_files_do_not_vote(self):
        self.assertEqual(
            roadmap_rows.measured_row(["docs/x.md"], self.rows),
            (None, ()),
        )

    def test_item_row_plurality_and_kinds(self):
        measured = roadmap_rows.IssueRow(
            num=1, measured_slug="alpha", pr=9,
        )
        predicted = roadmap_rows.IssueRow(
            num=2,
            prediction=roadmap_rows.Prediction(kind="row", slug="beta"),
        )
        item = roadmap_rows.item_row([measured, predicted])
        # One vote each: measured weight breaks the tie, and
        # the line names both kinds the evidence came in.
        self.assertEqual(item.slug, "alpha")
        self.assertEqual(item.kind_name(), "measured+predicted")
        self.assertEqual(item.satellites, ("beta",))


class MissLineTests(unittest.TestCase):
    VALID = {"alpha": "Alpha", "beta": "Beta"}

    def test_prediction_contradicted_by_measurement(self):
        ev = roadmap_rows.IssueRow(
            num=7, measured_slug="beta", pr=12,
            prediction=roadmap_rows.Prediction(kind="row", slug="alpha"),
        )
        lines = roadmap_rows.miss_lines(ev, self.VALID)
        self.assertEqual(len(lines), 1)
        self.assertIn("contradicted by its closing PR #12", lines[0])
        self.assertIn("a derivation miss", lines[0])

    def test_label_disagrees_with_record(self):
        ev = roadmap_rows.IssueRow(
            num=8, label_slug="alpha",
            prediction=roadmap_rows.Prediction(kind="row", slug="beta"),
        )
        lines = roadmap_rows.miss_lines(ev, self.VALID)
        self.assertEqual(len(lines), 1)
        self.assertIn("carries row:alpha", lines[0])
        self.assertIn("names beta", lines[0])

    def test_label_without_record(self):
        ev = roadmap_rows.IssueRow(num=9, label_slug="alpha")
        lines = roadmap_rows.miss_lines(ev, self.VALID)
        self.assertEqual(len(lines), 1)
        self.assertIn("no derivation record stands", lines[0])

    def test_record_naming_an_undeclared_row(self):
        ev = roadmap_rows.IssueRow(
            num=10,
            prediction=roadmap_rows.Prediction(kind="row", slug="nowhere"),
        )
        lines = roadmap_rows.miss_lines(ev, self.VALID)
        self.assertEqual(len(lines), 1)
        self.assertIn("does not declare", lines[0])

    def test_agreeing_witnesses_are_silent(self):
        ev = roadmap_rows.IssueRow(
            num=11, label_slug="beta",
            prediction=roadmap_rows.Prediction(kind="row", slug="beta"),
        )
        self.assertEqual(roadmap_rows.miss_lines(ev, self.VALID), [])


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


DRIFT_SOURCE = """\
milestones:
  M1: Core

items:
  - id: contradicted-piece
    title: Contradicted piece
    milestone: M1
    issue: 46
    status: done
  - id: disagreeing-piece
    title: Disagreeing piece
    milestone: M1
    issue: 47
    status: planned
  - id: orphan-label-piece
    title: Orphan label piece
    milestone: M1
    issue: 48
    status: planned
  - id: undeclared-piece
    title: Undeclared piece
    milestone: M1
    issue: 49
    status: planned
  - id: tidy-row-piece
    title: Tidy row piece
    milestone: M1
    issue: 50
    status: planned
"""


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
