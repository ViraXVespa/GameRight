from sweepretirekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import retirecollect, retireverify, retirewatch
from gameright.core.retireverify import Evidence, disposition
from sweepretirekit import NO_PRS, RepoFixture, git, git_init


class SafeTests(RepoFixture):
    def test_merged_clean_branch_is_safe(self):
        git(self.candidate, "checkout", "-b", "done")
        cls, reason = self.verdict()
        self.assertEqual(cls, retireverify.SAFE)
        self.assertIn("HEAD in origin/main", reason)

    def test_detached_head_at_main_is_safe(self):
        git(self.candidate, "checkout", "--detach", "HEAD")
        ev = self.verify()
        self.assertIsNone(ev.branch)
        self.assertEqual(disposition(ev)[0], retireverify.SAFE)


class UnmergedTests(RepoFixture):
    def test_dirty_tree_holds_unmerged_work(self):
        (self.candidate / "f.txt").write_text("changed\n")
        cls, reason = self.verdict()
        self.assertEqual(cls, retireverify.UNMERGED)
        self.assertIn("1 modified", reason)

    def test_untracked_file_holds_unmerged_work(self):
        (self.candidate / "new.txt").write_text("new\n")
        cls, reason = self.verdict()
        self.assertEqual(cls, retireverify.UNMERGED)
        self.assertIn("1 untracked", reason)

    def test_commits_outside_main_hold(self):
        git(self.candidate, "checkout", "-b", "wip")
        (self.candidate / "f.txt").write_text("two\n")
        git(self.candidate, "commit", "-am", "wip")
        cls, reason = self.verdict()
        self.assertEqual(cls, retireverify.UNMERGED)
        self.assertIn("not in origin/main", reason)

    def test_unpushed_commits_hold(self):
        git(self.candidate, "checkout", "-b", "feat")
        (self.candidate / "f.txt").write_text("two\n")
        git(self.candidate, "commit", "-am", "feat work")
        git(self.candidate, "push", "origin", "feat")
        # main absorbs the branch elsewhere, then moves on;
        # the candidate resets onto main: its HEAD stands in
        # main, but origin/feat has never seen the last commit.
        git(self.seed, "fetch", "origin")
        git(self.seed, "merge", "origin/feat")
        (self.seed / "g.txt").write_text("three\n")
        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "onward")
        git(self.seed, "push", "origin", "main")
        git(self.candidate, "fetch", "origin")
        git(self.candidate, "reset", "--hard", "origin/main")
        ev = self.verify()
        self.assertTrue(ev.head_in_main)
        self.assertEqual(ev.unpushed, 1)
        cls, reason = disposition(ev)
        self.assertEqual(cls, retireverify.UNMERGED)
        self.assertIn("unpushed", reason)


class DisqualifiedTests(RepoFixture):
    def test_open_pr_disqualifies(self):
        git(self.candidate, "checkout", "-b", "done")
        cls, reason = self.verdict(
            gh_json=lambda *a: [{"number": 42}])
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("open PR #42", reason)

    def test_failed_pr_read_holds(self):
        git(self.candidate, "checkout", "-b", "done")
        cls, reason = self.verdict(gh_json=lambda *a: None)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("could not be completed", reason)

    def test_live_process_disqualifies(self):
        rows = [(4321, str(self.candidate), "sleep 60")]
        cls, reason = self.verdict(process_rows=rows)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("4321", reason)

    def test_unread_process_table_holds(self):
        ev = retirecollect.collect(
            self.candidate, gh_json=NO_PRS, process_rows=None)
        self.assertIsNone(ev.process_pids)
        cls, reason = disposition(ev)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("live-process evidence unreadable", reason)

    def test_consumer_config_ref_disqualifies(self):
        surfaces = self.root / "surfaces"
        surfaces.mkdir()
        (surfaces / "tool.py").write_text(
            f'TARGET = "{self.candidate}"\n')
        refs = retirewatch.consumer_refs(
            [self.candidate.name], [surfaces], [self.candidate])
        cls, reason = self.verdict(consumers=refs[self.candidate.name],
                                   consumer_surfaces=1)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("consumer reference in", reason)

    def test_consumer_record_ref_alone_does_not_disqualify(self):
        surfaces = self.root / "surfaces"
        surfaces.mkdir()
        (surfaces / "notes.md").write_text(
            f"the {self.candidate.name} tree stood here\n")
        refs = retirewatch.consumer_refs(
            [self.candidate.name], [surfaces], [self.candidate])
        config, record = refs[self.candidate.name]
        self.assertEqual(config, [])
        self.assertEqual(len(record), 1)
        cls, _ = self.verdict(consumers=(config, record),
                              consumer_surfaces=1)
        self.assertEqual(cls, retireverify.SAFE)

    def test_main_worktree_with_linked_worktrees_disqualifies(self):
        linked = self.root / "linked"
        git(self.candidate, "worktree", "add", str(linked), "-b",
            "done")
        cls, reason = self.verdict()
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("main worktree", reason)
        # the linked worktree itself judges on its own facts
        cls, _ = self.verdict(linked)
        self.assertEqual(cls, retireverify.SAFE)


class UnreadableTests(RepoFixture):
    def test_missing_path_holds(self):
        cls, reason = self.verdict(self.root / "nope")
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("state unreadable", reason)

    def test_orphaned_worktree_holds(self):
        orphan = self.root / "orphan"
        orphan.mkdir()
        (orphan / ".git").write_text("gitdir: /nonexistent/x\n")
        cls, reason = self.verdict(orphan)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("state unreadable", reason)

    def test_empty_repo_holds(self):
        empty = self.root / "emptyrepo"
        empty.mkdir()
        git_init(empty, "init", "-b", "main", str(empty))
        cls, reason = self.verdict(empty)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("no HEAD", reason)


class NonGitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def verdict(self, path):
        ev = retirecollect.collect(path, process_rows=[])
        return disposition(ev)

    def test_empty_dir_is_disqualified(self):
        d = self.root / "empty"
        d.mkdir()
        cls, reason = self.verdict(d)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("empty directory", reason)

    def test_content_dir_is_disqualified(self):
        d = self.root / "stuff"
        d.mkdir()
        (d / "a.txt").write_text("x\n")
        cls, reason = self.verdict(d)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("not mechanically verifiable", reason)

    def test_nested_git_is_disqualified(self):
        d = self.root / "outer"
        inner = d / "inner"
        inner.mkdir(parents=True)
        git_init(inner, "init", "-b", "main", str(inner))
        cls, reason = self.verdict(d)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("nested git repo (inner)", reason)
