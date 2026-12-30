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


class JudgeForeignCurrencyTests(unittest.TestCase):
    """judge_currency over a tree in another repo (issue
    #2876): the tree's history cannot weigh the judge, so
    the currency is weighed on the judge's own line — the
    source head against its own repo's standing head, read
    from the source checkout's remote-tracking refs."""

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

    def _clone(self, origin, name):
        import subprocess

        target = self.root / name
        subprocess.run(
            ["git", "clone", "-q", str(origin), str(target)],
            check=True,
        )
        _git(target, "config", "user.email",
             "judge-tests@example.invalid")
        _git(target, "config", "user.name", "Judge Tests")
        return target

    def _foreign_tree(self):
        tree = self.root / "foreign"
        _repo(tree, ["foreign-one"])
        return tree

    def test_foreign_current_at_the_standing_head(self):
        origin = self.root / "origin"
        _first, second = _repo(origin, ["one", "two"])
        source = self._clone(origin, "source")
        tree = self._foreign_tree()
        currency, source_head, tree_head = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "foreign-current")
        self.assertEqual(source_head, second)
        self.assertEqual(
            tree_head, _git(tree, "rev-parse", "HEAD"))
        self.assertEqual(
            judge.source_standing_head(self._judge(source)),
            second,
        )

    def test_foreign_current_ahead_of_the_standing_head(self):
        origin = self.root / "origin"
        _repo(origin, ["one"])
        source = self._clone(origin, "source")
        _git(source, "commit", "-q", "--allow-empty", "-m", "local")
        tree = self._foreign_tree()
        currency, source_head, _ = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "foreign-current")
        self.assertEqual(
            source_head, _git(source, "rev-parse", "HEAD"))

    def test_foreign_stale_behind_the_standing_head(self):
        origin = self.root / "origin"
        first, second = _repo(origin, ["one", "two"])
        source = self._clone(origin, "source")
        _git(source, "reset", "-q", "--hard", first)
        tree = self._foreign_tree()
        currency, source_head, _ = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "foreign-stale")
        self.assertEqual(source_head, first)
        self.assertEqual(
            judge.source_standing_head(self._judge(source)),
            second,
        )

    def test_foreign_without_a_standing_head_is_unknown(self):
        # The source stands on no remote line at all: the
        # foreign weighing has nothing to weigh against,
        # and the provenance stands unestablished.
        source = self.root / "source"
        _repo(source, ["source-one"])
        tree = self._foreign_tree()
        currency, source_head, _ = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "unknown")
        self.assertIsNotNone(source_head)
        self.assertIsNone(
            judge.source_standing_head(self._judge(source)))

    def test_own_line_diverged_is_unknown(self):
        import subprocess

        seed = self.root / "seed"
        (base,) = _repo(seed, ["one"])
        origin = self.root / "origin"
        subprocess.run(
            ["git", "clone", "-q", "--bare", str(seed),
             str(origin)],
            check=True,
        )
        source = self._clone(origin, "source")
        _git(source, "commit", "-q", "--allow-empty", "-m", "ours")
        other = self._clone(origin, "other")
        _git(other, "commit", "-q", "--allow-empty", "-m", "theirs")
        branch = _git(other, "rev-parse", "--abbrev-ref", "HEAD")
        subprocess.run(
            ["git", "-C", str(other), "push", "-q", "origin",
             f"HEAD:{branch}"],
            check=True,
        )
        _git(source, "fetch", "-q", "origin")
        self.assertNotEqual(
            judge.source_standing_head(self._judge(source)),
            base,
        )
        tree = self._foreign_tree()
        currency, _, _ = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "unknown")

    def test_diverged_lines_of_one_repo_stay_unknown(self):
        # The source head stands as a commit in the tree's
        # own repository (two unrelated lines of one repo):
        # not a foreign judgment at all — the standing
        # unknown, never the foreign form.
        origin = self.root / "origin"
        (first,) = _repo(origin, ["one"])
        home_branch = _git(
            origin, "rev-parse", "--abbrev-ref", "HEAD")
        _git(origin, "checkout", "-q", "--orphan", "other-line")
        _git(origin, "commit", "-q", "--allow-empty",
             "-m", "other-one")
        other_head = _git(origin, "rev-parse", "HEAD")
        _git(origin, "checkout", "-q", home_branch)
        tree = self._clone(origin, "tree")
        source = self._clone(origin, "source")
        _git(source, "checkout", "-q", "other-line")
        self.assertEqual(
            _git(source, "rev-parse", "HEAD"), other_head)
        self.assertEqual(
            _git(tree, "rev-parse", "HEAD"), first)
        currency, source_head, tree_head = judge.judge_currency(
            self._judge(source), tree
        )
        self.assertEqual(currency, "unknown")
        self.assertEqual(source_head, other_head)
        self.assertEqual(tree_head, first)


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
