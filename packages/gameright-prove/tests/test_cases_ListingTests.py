from caseskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.prove.prove import cases_listing, prove_cases, prove_coverage
from caseskit import make_tree


class ListingTests(unittest.TestCase):
    def test_listing_states_and_order(self):
        text = """cases:
  first:
    covers: [combat]
    when: ["*"]
    run: catalogs
    judge: exit
    skip: "waiting on the fixture"
  second:
    covers: [boot]
    when: ["src/boot/*"]
    run: "python3 tools/boot.py"
    judge: result
    enabled: false
"""
        found = cases_listing(make_tree(case_text=text))
        self.assertEqual(found.status, "PASS")
        body = found.lines
        self.assertLess(
            next(i for i, line in enumerate(body) if line.startswith("first:")),
            next(i for i, line in enumerate(body) if line.startswith("second:")),
        )
        joined = "\n".join(body)
        self.assertIn("SKIPPED: waiting on the fixture", joined)
        self.assertIn("DISABLED", joined)

    def test_listing_no_declaration_is_info(self):
        found = cases_listing(make_tree(case_text=None))
        self.assertEqual(found.status, "INFO")
        self.assertIn("no routing table", "\n".join(found.lines))

    def test_listing_unknown_area_refused(self):
        text = """cases:
  x:
    covers: [dungeon]
    when: ["*"]
    run: catalogs
    judge: exit
"""
        found = cases_listing(make_tree(case_text=text))
        self.assertEqual(found.status, "FAIL")
        self.assertIn("dungeon", "\n".join(found.lines))


class DispatchTests(unittest.TestCase):
    """The two commands dispatch through the CLI: the listing
    renders the fixture's declaration, and coverage renders
    its verdict — the same surfaces the shell sees."""

    def run_cli(self, argv, root: Path):
        with tempfile.TemporaryDirectory() as log_root:
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=Path(log_root))
        return code, stream.getvalue().splitlines()

    def test_cases_dispatches(self):
        root = make_tree()
        code, lines = self.run_cli(["prove", "cases", "--root", str(root)], root)
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS"))
        self.assertIn("guard-action-lands", "\n".join(lines))

    def test_coverage_dispatches(self):
        root = make_tree()
        code, lines = self.run_cli(["prove", "coverage", "--root", str(root)], root)
        self.assertEqual(code, 1)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"))
        self.assertIn("unproved=3", lines[-1])


if __name__ == "__main__":
    unittest.main()
