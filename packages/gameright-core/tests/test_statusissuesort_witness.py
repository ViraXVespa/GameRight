from statusissuesortkit import *  # noqa: F401,F403
import unittest
from gameright.core import statusissuesort as sort_mod
from statusissuesortkit import CFG, FakeGh, entry_of, record, tables


class SorterWitnessTests(unittest.TestCase):
    def sort(self, issues, dry_run=False):
        gh = FakeGh(issues)
        sorter = sort_mod.IssueSort(gh, CFG, tables())
        report = {
            f"#{n}": outcome
            for n, outcome in sorter.sweep(dry_run=dry_run)
        }
        return gh, report

    def test_missing_row_label_applied_and_default_desk(self):
        gh, report = self.sort(
            [record(1, "Row (predicted): smoke\n\nThe harness work.")]
        )
        self.assertEqual(report["#1"], "row-labelled+desk-defaulted")
        self.assertIn("row:smoke", gh.issues[1]["labels"])
        self.assertIn("desk:pool", gh.issues[1]["labels"])
        body = gh.posts[0][1]
        self.assertIn(sort_mod.SORT_MARK, body)
        self.assertIn("Labels applied", body)
        self.assertIn("`row:smoke`", body)
        self.assertIn("`desk:pool`", body)
        # The verifying check reads the acted-on issue clean.
        self.assertEqual(entry_of(gh.issues[1])["findings"], [])

    def test_disagreement_relabels_to_the_record(self):
        gh, report = self.sort(
            [record(2, "Row (predicted): smoke", labels=["row:catalog", "desk:hq"])]
        )
        self.assertEqual(report["#2"], "row-relabelled")
        self.assertEqual(
            sorted(gh.issues[2]["labels"]), ["desk:hq", "row:smoke"]
        )
        self.assertEqual(entry_of(gh.issues[2])["findings"], [])

    def test_none_record_drops_the_label(self):
        gh, report = self.sort(
            [record(3, "Row: none — programme", labels=["row:smoke", "desk:hq"])]
        )
        self.assertEqual(report["#3"], "row-label-dropped")
        self.assertNotIn("row:smoke", gh.issues[3]["labels"])
        self.assertEqual(entry_of(gh.issues[3])["findings"], [])

    def test_multi_label_trims_to_the_record(self):
        gh, report = self.sort(
            [record(4, "Row (predicted): catalog",
                    labels=["row:smoke", "row:catalog", "desk:hq"])]
        )
        self.assertEqual(report["#4"], "row-labels-trimmed")
        self.assertEqual(
            gh.issues[4]["labels"], ["row:catalog", "desk:hq"]
        )
        self.assertEqual(entry_of(gh.issues[4])["findings"], [])

    def test_label_without_record_is_named_never_acted(self):
        gh, report = self.sort(
            [record(5, "No derivation stands yet.",
                    labels=["row:smoke", "desk:hq"])]
        )
        self.assertEqual(report["#5"], "named")
        self.assertEqual(gh.issues[5]["labels"], ["row:smoke", "desk:hq"])
        self.assertEqual(gh.adds, [])
        self.assertEqual(gh.removes, [])
        body = gh.posts[0][1]
        self.assertIn(
            "carries row:smoke but no derivation record stands", body
        )
        # The check's finding stands — it is a person's to cure.
        self.assertIn(
            "label-without-record",
            [f["kind"] for f in entry_of(gh.issues[5])["findings"]],
        )

    def test_undeclared_record_is_named_never_labelled(self):
        gh, report = self.sort(
            [record(6, "Row (predicted): mystery", labels=["desk:hq"])]
        )
        self.assertEqual(report["#6"], "named")
        self.assertFalse(
            any(l.startswith("row:") for l in gh.issues[6]["labels"])
        )
        self.assertIn("does not declare", gh.posts[0][1])

    def test_multi_label_without_record_is_named(self):
        gh, report = self.sort(
            [record(7, "Still deriving.",
                    labels=["row:smoke", "row:catalog", "desk:hq"])]
        )
        self.assertEqual(report["#7"], "named")
        self.assertIn("Named for a person", gh.posts[0][1])
        self.assertEqual(gh.removes, [])

    def test_template_suggestion_named_not_labelled(self):
        gh, report = self.sort(
            [record(8, "Filed from the template.",
                    labels=["benchmark", "desk:hq"])]
        )
        self.assertEqual(report["#8"], "named")
        self.assertIn("Suggested row: bench", gh.posts[0][1])
        self.assertNotIn("row:bench", gh.issues[8]["labels"])

    def test_ownership_suggestion_names_the_door(self):
        gh, _report = self.sort(
            [record(9, "see tools/smoke.py for the harness",
                    labels=["desk:hq"])]
        )
        body = gh.posts[0][1]
        self.assertIn("Suggested row: smoke", body)
        self.assertIn("its door: front", body)

    def test_doorless_ownership_names_itself_doorless(self):
        gh, _report = self.sort(
            [record(10, "tools/bench.py is slow", labels=["desk:hq"])]
        )
        self.assertIn("doorless", gh.posts[0][1])

    def test_organized_board_changes_nothing(self):
        issues = [
            record(11, "Row (predicted): smoke", labels=["row:smoke", "desk:pool"]),
            record(12, "Row: none — programme", labels=["desk:hq"]),
        ]
        gh, report = self.sort(issues)
        self.assertEqual(report, {"#11": "clean", "#12": "clean"})
        self.assertEqual(gh.posts, [])
        self.assertEqual(gh.adds, [])
        self.assertEqual(gh.removes, [])

    def test_second_pass_reads_the_firsts_board_quietly(self):
        issues = [
            record(1, "Row (predicted): smoke\n\nThe harness work."),
            record(5, "No derivation stands yet.",
                   labels=["row:smoke", "desk:hq"]),
        ]
        gh, _first = self.sort(issues)
        calls = (len(gh.posts), len(gh.adds), len(gh.removes))
        sorter = sort_mod.IssueSort(gh, CFG, tables())
        report = {f"#{n}": o for n, o in sorter.sweep()}
        self.assertEqual(
            (len(gh.posts), len(gh.adds), len(gh.removes)), calls
        )
        self.assertEqual(report["#1"], "sorted")
        self.assertEqual(report["#5"], "sorted")

    def test_dry_run_changes_nothing(self):
        issues = [record(1, "Row (predicted): smoke")]
        gh, report = self.sort(issues, dry_run=True)
        self.assertEqual(report["#1"], "row-labelled+desk-defaulted")
        self.assertEqual(gh.posts, [])
        self.assertEqual(gh.adds, [])
        self.assertEqual(gh.issues[1]["labels"], [])

    def test_unread_vocabulary_stands_the_row_acts_down(self):
        gh = FakeGh([record(1, "Row (predicted): smoke")])
        sorter = sort_mod.IssueSort(
            gh, CFG, sort_mod.Tables(None, {}, {}, set())
        )
        report = {f"#{n}": o for n, o in sorter.sweep()}
        self.assertEqual(gh.adds, [(1, "desk:pool")])
        self.assertEqual(report["#1"], "desk-defaulted")
        self.assertEqual(gh.removes, [])
        self.assertFalse(
            any(label.startswith("row:") for _n, label in gh.adds)
        )
