from lookkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.look.look import (
    changed_list,
    decl_span,
    func_lookup,
    route_card,
    stat_paths,
    xref_search,
)
from lookkit import TreeCase, git


class StatTests(TreeCase):
    def test_stat_reports_shape_without_a_body(self):
        found = stat_paths(self.root, "scripts/combat.gd")
        joined = "\n".join(found.lines)
        self.assertEqual(found.fields["files"], 1)
        self.assertIn("scripts/combat.gd\t", joined)
        folder = stat_paths(self.root, "scripts", glob="*.gd")
        self.assertGreaterEqual(folder.fields["files"], 3)
        plain_folder = stat_paths(self.root, "scripts")
        self.assertIn("--glob", "\n".join(plain_folder.lines))
        missing = stat_paths(self.root, "gone.txt")
        self.assertEqual(missing.status, "FAIL")


class ChangedTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "repo"
        self.root.mkdir()
        git(self.root, "init", "-q")
        (self.root / "a.txt").write_text("one\n", encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "first")
        (self.root / "a.txt").write_text("one two\n", encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "second")
        (self.root / "b.txt").write_text("new\n", encoding="utf-8")

    def test_worktree_changes_with_sizes(self):
        found = changed_list(self.root)
        self.assertEqual(found.fields["count"], 1)
        self.assertIn("b.txt", "\n".join(found.lines))

    def test_since_a_commit(self):
        found = changed_list(self.root, since="HEAD~1")
        rels = "\n".join(found.lines)
        self.assertIn("a.txt", rels)
        self.assertNotIn("b.txt", rels)  # uncommitted: not in the range
        bad = changed_list(self.root, since="zzzqqq")
        self.assertEqual(bad.status, "INFO")

    def test_history_compares_paths(self):
        found = changed_list(self.root, history="a.txt")
        self.assertIn("second", "\n".join(found.lines))

    def test_scope_filters(self):
        found = changed_list(self.root, scope="scripts")
        self.assertEqual(found.fields["count"], 0)

    def test_non_repo_degrades_to_info(self):
        plain = Path(self._tmp.name) / "plain"
        plain.mkdir()
        found = changed_list(plain)
        self.assertEqual(found.status, "INFO")
        self.assertIn("not a git working tree", "\n".join(found.lines))
