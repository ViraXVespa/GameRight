from rowskit import *  # noqa: F401,F403
import unittest
from gameright.doc import codemap, roadmap as roadmap_mod
from gameright.doc import roadmap_rows
from rowskit import CODEMAP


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
