from rulingskit import *  # noqa: F401,F403
import unittest
from gameright.core.rulings import (
    brief,
    governing,
    load_rulings,
    review_due,
    ruling_line,
    rulings_section,
    specificity,
)
from rulingskit import make_tree, record


class LoadTests(unittest.TestCase):
    def test_no_record_is_a_named_absence(self):
        tmp, root = make_tree(None)
        self.addCleanup(tmp.cleanup)
        records, problems = load_rulings(root)
        self.assertIsNone(records)
        self.assertEqual(problems, [])

    def test_a_well_formed_record_loads_with_defaults(self):
        tmp, root = make_tree([record()])
        self.addCleanup(tmp.cleanup)
        records, problems = load_rulings(root)
        self.assertEqual(problems, [])
        self.assertEqual(len(records), 1)
        loaded = records[0]
        self.assertEqual(loaded["effective_status"], "standing")
        self.assertEqual(loaded["reviewed"], "2026-12-01")

    def test_malformed_lines_are_named_not_dropped(self):
        tmp, root = make_tree('{"id": "x"}\nnot json\n')
        self.addCleanup(tmp.cleanup)
        records, problems = load_rulings(root)
        self.assertEqual(records, [])
        self.assertEqual(len(problems), 2)
        self.assertIn("line 1", problems[0])
        self.assertIn("line 2", problems[1])

    def test_a_retired_ruling_without_its_why_is_refused(self):
        tmp, root = make_tree([record(status="retired")])
        self.addCleanup(tmp.cleanup)
        _records, problems = load_rulings(root)
        self.assertTrue(any("why" in p for p in problems))

    def test_a_retired_ruling_keeps_its_why(self):
        tmp, root = make_tree(
            [record(status="retired", why="The dungeon moved.")]
        )
        self.addCleanup(tmp.cleanup)
        records, problems = load_rulings(root)
        self.assertEqual(problems, [])
        self.assertEqual(records[0]["why"], "The dungeon moved.")
        self.assertEqual(records[0]["effective_status"], "retired")

    def test_duplicate_ids_are_refused(self):
        tmp, root = make_tree([record(), record(text="Again.")])
        self.addCleanup(tmp.cleanup)
        _records, problems = load_rulings(root)
        self.assertTrue(any("unique" in p for p in problems))

    def test_a_bad_surface_kind_is_refused(self):
        tmp, root = make_tree([record(surfaces=["planet:music"])])
        self.addCleanup(tmp.cleanup)
        _records, problems = load_rulings(root)
        self.assertTrue(any("surface" in p for p in problems))

    def test_supersession_is_derived_from_the_chain(self):
        tmp, root = make_tree(
            [
                record(id="r-old", recorded="2026-11-01"),
                record(
                    id="r-new",
                    recorded="2026-12-10",
                    supersedes="r-old",
                ),
            ]
        )
        self.addCleanup(tmp.cleanup)
        records, problems = load_rulings(root)
        self.assertEqual(problems, [])
        by_id = {r["id"]: r for r in records}
        self.assertEqual(
            by_id["r-old"]["effective_status"], "superseded"
        )
        self.assertEqual(by_id["r-old"]["superseded_by"], "r-new")
        self.assertEqual(
            by_id["r-new"]["effective_status"], "standing"
        )

    def test_a_supersedes_naming_nothing_is_refused(self):
        tmp, root = make_tree([record(supersedes="r-ghost")])
        self.addCleanup(tmp.cleanup)
        _records, problems = load_rulings(root)
        self.assertTrue(any("supersedes" in p for p in problems))


class GoverningTests(unittest.TestCase):
    def _records(self, specs) -> list[dict]:
        tmp, root = make_tree(specs)
        self.addCleanup(tmp.cleanup)
        records, problems = load_rulings(root)
        self.assertEqual(problems, [])
        return records

    def test_only_standing_rulings_govern(self):
        records = self._records(
            [
                record(id="r-stand"),
                record(id="r-prop", status="proposed"),
                record(
                    id="r-ret", status="retired", why="Done."
                ),
            ]
        )
        ranked = governing(records, [], [])
        self.assertEqual([r["id"] for r in ranked], ["r-stand"])

    def test_a_path_query_scopes_by_glob(self):
        records = self._records(
            [
                record(id="r-music", paths=["music/*"]),
                record(id="r-code", paths=["src/*"]),
            ]
        )
        ranked = governing(records, ["music/theme.ogg"], [])
        self.assertEqual([r["id"] for r in ranked], ["r-music"])

    def test_a_surface_query_scopes_by_surface(self):
        records = self._records(
            [
                record(
                    id="r-cmd",
                    paths=[],
                    surfaces=["command:status orient"],
                ),
                record(id="r-music", paths=["music/*"]),
            ]
        )
        ranked = governing(records, [], ["command:status orient"])
        self.assertEqual([r["id"] for r in ranked], ["r-cmd"])

    def test_the_ranking_is_specificity_then_recency(self):
        records = self._records(
            [
                record(
                    id="r-broad",
                    paths=["packages/*"],
                    recorded="2026-12-12",
                ),
                record(
                    id="r-deep",
                    paths=["packages/gameright-core/src/*"],
                    recorded="2026-11-01",
                ),
                record(
                    id="r-mid-old",
                    paths=["packages/gameright-core/*"],
                    recorded="2026-11-02",
                ),
                record(
                    id="r-mid-new",
                    paths=["packages/gameright-core/*"],
                    recorded="2026-12-02",
                ),
            ]
        )
        ranked = governing(
            records, ["packages/gameright-core/src/x.py"], []
        )
        self.assertEqual(
            [r["id"] for r in ranked],
            ["r-deep", "r-mid-new", "r-mid-old", "r-broad"],
        )

    def test_specificity_counts_literal_characters(self):
        self.assertGreater(
            specificity("packages/gameright-core/src/*"),
            specificity("packages/*"),
        )


class BriefTests(unittest.TestCase):
    def test_the_overflow_is_named_never_silently_cut(self):
        ranked = [
            {"id": f"r-{i}", "text": "x" * 200,
             "author": "A", "recorded": "2026-12-01",
             "source": "issue #1"}
            for i in range(5)
        ]
        served, overflow = brief(ranked, budget=500)
        self.assertGreaterEqual(len(served), 1)
        self.assertLess(len(served), 5)
        self.assertEqual(
            [r["id"] for r in served]
            + overflow,
            [r["id"] for r in ranked],
        )

    def test_the_top_ruling_is_served_even_over_budget(self):
        ranked = [
            {"id": "r-big", "text": "x" * 5000,
             "author": "A", "recorded": "2026-12-01",
             "source": "issue #1"}
        ]
        served, overflow = brief(ranked, budget=100)
        self.assertEqual([r["id"] for r in served], ["r-big"])
        self.assertEqual(overflow, [])

    def test_a_ruling_line_carries_its_citation(self):
        line = ruling_line(record())
        self.assertIn("The dungeon music is Bitter.", line)
        self.assertIn("Vira, 2026-12-01", line)
        self.assertIn("source: issue #743", line)
