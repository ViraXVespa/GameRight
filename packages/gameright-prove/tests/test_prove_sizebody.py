"""The two size commands' served-body form (issue #2718).

The Author's output principle: a command's default output is
its verdict; detail is the exception. These specimens stand at
the CLI boundary: on a tree carrying baselined standing debt
the default body of `prove file-cap` and `prove docs-size` is
the verdict, the population as counts, and the exception
lines — no population rows — while `--all` serves the whole
standing body, and the judges' API record (the `Found` the
programmatic consumers read) stands whole either way.
"""
import io
import tempfile
import unittest
from pathlib import Path

from filecapkit import PY_ROUTES, git, sized, write  # noqa: F401

from gameright.core import cli
from gameright.prove.prove import docs_size, file_cap

RULESET = (
    "checks:\n"
    "  docs-size:\n"
    "    limit: 100\n"
    "    tiers:\n"
    "      guide:\n"
    "        limit: 1000\n"
    "        when: [\"docs/*.md\"]\n"
)
DOC_TIERS = (("guide", 1000, ("docs/*.md",)),)


class SizeBodyTestsBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, ".gitignore", "__pycache__/\n")

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root)
        return code, stream.getvalue().splitlines()

    def commit_all(self, message="standing"):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)


class FileCapBodyTests(SizeBodyTestsBase):
    def _baselined_tree(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 300)
        sized(self.root, "src/band.py", 70)
        found = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.commit_all()

    def test_default_body_is_exceptions_only_on_baselined_debt(self):
        self._baselined_tree()
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.root)]
        )
        self.assertEqual(code, 0, lines)
        self.assertFalse(
            any(
                line.startswith(("OVER\t", "BAND\t", "DUPE\t", "COMPONENT\t"))
                for line in lines
            ),
            lines,
        )
        self.assertTrue(
            any(
                line.startswith("baseline: design/file-cap-baseline.json")
                for line in lines
            ),
            lines,
        )
        self.assertTrue(
            any(
                line.startswith("counts: ") and "baselined=1" in line
                for line in lines
            ),
            lines,
        )

    def test_all_serves_the_whole_population(self):
        self._baselined_tree()
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.root), "--all"]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(
            any(line.startswith("OVER\t") for line in lines), lines
        )
        self.assertTrue(
            any(line.startswith("BAND\t") for line in lines), lines
        )

    def test_new_debt_is_carried_as_the_exception_line(self):
        self._baselined_tree()
        sized(self.root, "src/newbig.py", 300)
        self.commit_all("growth")
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.root)]
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(
            any(
                line.startswith("NEW\t") and "src/newbig.py" in line
                for line in lines
            ),
            lines,
        )
        self.assertFalse(
            any(line.startswith(("OVER\t", "BAND\t")) for line in lines),
            lines,
        )

    def test_without_a_baseline_the_over_rows_are_the_failures(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 300)
        sized(self.root, "src/band.py", 70)
        self.commit_all()
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.root)]
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(
            any(line.startswith("OVER\t") for line in lines), lines
        )
        self.assertFalse(
            any(line.startswith("BAND\t") for line in lines), lines
        )

    def test_the_api_record_stands_whole(self):
        # bot-status's punch list parses the cap rows from the
        # API Found; the served-body form never reaches it.
        self._baselined_tree()
        found = file_cap(self.root)
        self.assertTrue(
            any(line.startswith("OVER\t") for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any(line.startswith("BAND\t") for line in found.lines),
            found.lines,
        )

    def test_exceptions_form_reads_whole_inside_the_budget(self):
        # The card's acceptance specimen: a tree carrying
        # standing (baselined) debt — its exceptions form reads
        # whole inside the stdout budget, no omitted middle.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        for index in range(30):
            sized(self.root, f"src/over{index}.py", 300)
            sized(self.root, f"src/band{index}.py", 70)
        found = file_cap(
            self.root, save_baseline="design/file-cap-baseline.json"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.commit_all()
        code, lines = self.run_cli(
            ["prove", "file-cap", "--root", str(self.root)]
        )
        self.assertEqual(code, 0, lines)
        body = "\n".join(lines[:-1])  # without the RESULT line
        self.assertLessEqual(len(lines) - 1, 46)
        self.assertLessEqual(len(body), 15_575)
        self.assertFalse(any("omitted" in line for line in lines), lines)


class DocsSizeBodyTests(SizeBodyTestsBase):
    def _baselined_tree(self):
        write(self.root, "design/prove_rules.yaml", RULESET)
        write(self.root, "docs/guide.md", "x" * 1300)
        found = docs_size(
            self.root,
            tiers=DOC_TIERS,
            save_baseline="design/docs-baseline.json",
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.commit_all()

    def test_default_body_is_exceptions_only_on_baselined_debt(self):
        self._baselined_tree()
        code, lines = self.run_cli(
            ["prove", "docs-size", "--root", str(self.root)]
        )
        self.assertEqual(code, 0, lines)
        self.assertFalse(
            any(" bytes=" in line for line in lines), lines
        )
        self.assertTrue(
            any(
                line.startswith("counts: ") and "baselined=1" in line
                for line in lines
            ),
            lines,
        )

    def test_all_serves_the_whole_listing(self):
        self._baselined_tree()
        code, lines = self.run_cli(
            ["prove", "docs-size", "--root", str(self.root), "--all"]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(any(" bytes=" in line for line in lines), lines)

    def test_growth_is_carried_as_the_exception_line(self):
        self._baselined_tree()
        write(self.root, "docs/guide.md", "x" * 1400)
        self.commit_all("growth")
        code, lines = self.run_cli(
            ["prove", "docs-size", "--root", str(self.root)]
        )
        self.assertEqual(code, 1, lines)
        self.assertTrue(
            any(
                line.startswith("GREW\t") and "docs/guide.md" in line
                for line in lines
            ),
            lines,
        )
        self.assertFalse(any(" bytes=" in line for line in lines), lines)

    def test_the_api_record_stands_whole(self):
        self._baselined_tree()
        found = docs_size(self.root, tiers=DOC_TIERS)
        self.assertTrue(
            any(" bytes=" in line for line in found.lines), found.lines
        )
