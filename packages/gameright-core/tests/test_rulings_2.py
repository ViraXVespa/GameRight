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
from rulingskit import TODAY, git, make_tree, record


class ReviewTests(unittest.TestCase):
    def test_a_passed_review_date_is_due(self):
        tmp, root = make_tree(
            [record(review_on="2026-12-01")]
        )
        self.addCleanup(tmp.cleanup)
        records, _ = load_rulings(root)
        due, _read = review_due(root, records, TODAY)
        self.assertEqual([d["id"] for d in due], ["r-one"])
        self.assertIn("review date", due[0]["reason"])

    def test_movement_in_governed_files_is_due(self):
        tmp, root = make_tree(
            [record(reviewed="2026-12-01", paths=["music/*"])]
        )
        self.addCleanup(tmp.cleanup)
        (root / "music").mkdir(exist_ok=True)
        (root / "music" / "theme.ogg").write_text("x")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "one", when="2026-11-20")
        (root / "music" / "theme.ogg").write_text("y")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "two", when="2026-12-10")
        records, _ = load_rulings(root)
        due, read = review_due(root, records, TODAY)
        self.assertTrue(read)
        self.assertEqual([d["id"] for d in due], ["r-one"])
        self.assertIn("moved on 2026-12-10", due[0]["reason"])

    def test_stillness_since_review_is_not_due(self):
        tmp, root = make_tree(
            [record(reviewed="2026-12-01", paths=["music/*"])]
        )
        self.addCleanup(tmp.cleanup)
        (root / "music").mkdir(exist_ok=True)
        (root / "music" / "theme.ogg").write_text("x")
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "one", when="2026-11-20")
        records, _ = load_rulings(root)
        due, read = review_due(root, records, TODAY)
        self.assertTrue(read)
        self.assertEqual(due, [])


class SectionTests(unittest.TestCase):
    def test_the_section_counts_the_lifecycle(self):
        tmp, root = make_tree(
            [
                record(id="r-stand"),
                record(id="r-prop", status="proposed"),
                record(id="r-ret", status="retired", why="Done."),
            ]
        )
        self.addCleanup(tmp.cleanup)
        section = rulings_section(root, today=TODAY)
        self.assertEqual(section["state"], "read")
        self.assertEqual(section["counts"]["standing"], 1)
        self.assertEqual(section["counts"]["proposed"], 1)
        self.assertEqual(section["counts"]["retired"], 1)
        self.assertEqual(
            [r["id"] for r in section["governing"]], ["r-stand"]
        )
        self.assertEqual(section["served"], ["r-stand"])
        self.assertEqual(section["overflow"], [])


if __name__ == "__main__":
    unittest.main()
