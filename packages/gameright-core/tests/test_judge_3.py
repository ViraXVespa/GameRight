from judgekit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import __version__, cli, judge
from judgekit import _git, _repo


class JudgeCurrencyTests(unittest.TestCase):
    """judge_currency over real git repos (issue #1761): the
    source head weighed against the tree's head in the tree's
    own history."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _judge(self, source):
        return judge.Judge(
            dist="gameright-fake",
            version="1.2.3",
            via="installed",
            where=source / "module.py",
            source=source,
        )

    def test_same_head_is_current(self):
        repo = self.root / "repo"
        (head,) = _repo(repo, ["one"])
        currency, source_head, tree_head = judge.judge_currency(
            self._judge(repo), repo
        )
        self.assertEqual(currency, "current")
        self.assertEqual(source_head, head)
        self.assertEqual(tree_head, head)

    def test_source_behind_the_tree_is_stale(self):
        import subprocess

        origin = self.root / "origin"
        first, _second = _repo(origin, ["one", "two"])
        tree = self.root / "tree"
        subprocess.run(
            ["git", "clone", "-q", str(origin), str(tree)], check=True
        )
        source = self.root / "source"
        subprocess.run(
            ["git", "clone", "-q", str(origin), str(source)], check=True
        )
        _git(source, "checkout", "-q", first)
        currency, source_head, tree_head = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "stale")
        self.assertEqual(source_head, first)
        self.assertEqual(tree_head, _git(tree, "rev-parse", "HEAD"))

    def test_source_ahead_of_the_tree_is_current(self):
        import subprocess

        origin = self.root / "origin"
        first, _second = _repo(origin, ["one", "two"])
        tree = self.root / "tree"
        subprocess.run(
            ["git", "clone", "-q", str(origin), str(tree)], check=True
        )
        _git(tree, "checkout", "-q", first)
        currency, source_head, _ = judge.judge_currency(
            self._judge(origin), tree
        )
        self.assertEqual(currency, "current")
        self.assertEqual(source_head, _git(origin, "rev-parse", "HEAD"))

    def test_unrelated_histories_are_unknown(self):
        source = self.root / "source"
        _repo(source, ["source-one"])
        tree = self.root / "tree"
        _repo(tree, ["tree-one"])
        currency, source_head, tree_head = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "unknown")
        self.assertIsNotNone(source_head)
        self.assertIsNotNone(tree_head)

    def test_no_recorded_source_is_unknown(self):
        tree = self.root / "tree"
        (head,) = _repo(tree, ["one"])
        bare = judge.Judge(
            dist="gameright-fake",
            version="1.2.3",
            via="installed",
            where=tree / "module.py",
        )
        currency, source_head, tree_head = judge.judge_currency(bare, tree)
        self.assertEqual(currency, "unknown")
        self.assertIsNone(source_head)
        self.assertEqual(tree_head, head)

    def test_source_that_is_no_git_tree_is_unknown(self):
        plain = self.root / "plain"
        plain.mkdir()
        tree = self.root / "tree"
        _repo(tree, ["one"])
        currency, source_head, _ = judge.judge_currency(
            self._judge(plain), tree
        )
        self.assertEqual(currency, "unknown")
        self.assertIsNone(source_head)

    def test_tree_that_is_no_git_tree_is_unknown(self):
        source = self.root / "source"
        (head,) = _repo(source, ["one"])
        plain = self.root / "plain"
        plain.mkdir()
        currency, source_head, tree_head = judge.judge_currency(
            self._judge(source), plain
        )
        self.assertEqual(currency, "unknown")
        self.assertEqual(source_head, head)
        self.assertIsNone(tree_head)


class RealInstallTests(unittest.TestCase):
    """The CI-shaped run: this suite executes inside an install of
    the tree's packages, so the real metadata names gameright-core
    as the judge of its own prove verdict — no seam fixtured."""

    def test_prove_deps_verdict_names_the_real_install(self):
        stream = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            code = cli.main(["prove", "deps"], stream=stream, log_root=Path(tmp))
        lines = stream.getvalue().splitlines()
        last = lines[-1]
        # The host may lack a declared program (CI stands its apt
        # chain down, issue #2211); either verdict names its judge.
        self.assertIn(code, (0, 1), lines)
        self.assertTrue(
            last.startswith("RESULT PASS" if code == 0 else "RESULT FAIL"), last
        )
        self.assertIn("checked=", last)
        self.assertIn("judged_by=gameright-core", last)
        self.assertIn(f"judge_version={__version__}", last)
        self.assertIn("judge_via=", last)


if __name__ == "__main__":
    unittest.main()
