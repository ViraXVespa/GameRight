"""The retirement verifier (issue #1047), ``sweep
retire-verify``: specimen directories in every disposition
class, built as real git trees in tempdirs — a merged
clean branch, a dirty tree,
unmerged and unpushed commits, an open PR, a live process,
a consumer reference, a main worktree with linked
worktrees standing on it, and the unreadable states
(orphaned worktree, missing path, empty repo, unread
process table) that must come back hold, never a guess.

No test touches a live repo or the network: git runs
against a local bare remote, the PR read's slug derivation
is fixtured to a GitHub slug (this VM's git wrapper eats
insteadOf config, and a real GitHub-shaped remote would
send fetches to the network), and the gh seam is a fake.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import retirecollect, retireverify, retirewatch
from gameright.core.retireverify import Evidence, disposition

NO_PRS = lambda *a: []  # noqa: E731


def git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), "-c", "user.name=T",
         "-c", "user.email=t@t", *args],
        capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if proc.returncode != 0:
        raise AssertionError(f"git {args} failed: {proc.stderr}")
    return proc.stdout.strip()


def git_init(cwd, *args):
    proc = subprocess.run(["git", "-c", "init.defaultBranch=main",
                           *args], cwd=cwd, capture_output=True,
                          text=True, stdin=subprocess.DEVNULL)
    if proc.returncode != 0:
        raise AssertionError(f"git {args} failed: {proc.stderr}")
    return proc.stdout.strip()


class RepoFixture(unittest.TestCase):
    """A bare remote, a seed clone that pushes main, and a
    candidate clone whose origin wears the GitHub shape."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.remote = self.root / "remote.git"
        git_init(self.root, "init", "--bare", "-b", "main",
                 str(self.remote))
        self.seed = self.root / "seed"
        git_init(self.root, "clone", str(self.remote), str(self.seed))
        (self.seed / "f.txt").write_text("one\n")
        git(self.seed, "add", ".")
        git(self.seed, "commit", "-m", "first")
        git(self.seed, "push", "origin", "main")
        self.candidate = self.root / "specimen"
        git_init(self.root, "clone", str(self.remote),
                 str(self.candidate))
        slug = mock.patch.object(
            retirecollect, "_repo_slug",
            lambda remote: "Example/Repo")
        slug.start()
        self.addCleanup(slug.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def verify(self, path=None, **kw):
        kw.setdefault("gh_json", NO_PRS)
        kw.setdefault("process_rows", [])
        kw.setdefault("fetch", False)
        return retirecollect.collect(path or self.candidate, **kw)

    def verdict(self, path=None, **kw):
        return disposition(self.verify(path, **kw))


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


class TableTests(unittest.TestCase):
    """The pure table's precedence: disqualified facts
    outrank unmerged work; unreadable outranks all."""

    def base(self, **kw):
        ev = Evidence(path="/x", name="x", kind="git", branch="b",
                      head="abc", main_ref="origin/main",
                      head_in_main=True, commits_not_in_main=0,
                      unpushed=0, open_prs=[], process_pids=[])
        for key, value in kw.items():
            setattr(ev, key, value)
        return ev

    def test_unreadable_outranks_everything(self):
        ev = self.base(kind="unreadable", unreadable="boom",
                       process_pids=[1], modified=3)
        cls, reason = disposition(ev)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("state unreadable", reason)

    def test_process_ref_outranks_dirty(self):
        ev = self.base(process_pids=[9], modified=3)
        cls, reason = disposition(ev)
        self.assertEqual(cls, retireverify.DISQUALIFIED)
        self.assertIn("live process", reason)

    def test_consumer_ref_outranks_unmerged(self):
        ev = self.base(consumer_config_refs=["/s/tool.py"],
                       head_in_main=False, commits_not_in_main=2)
        cls, _ = disposition(ev)
        self.assertEqual(cls, retireverify.DISQUALIFIED)


class ProcessTableTests(unittest.TestCase):
    def test_supplied_table_parses_and_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            table = Path(tmp) / "table.tsv"
            table.write_text(
                "101\t/work/tree\tvim file\n"
                "102\t/elsewhere\tsleep 1\n"
                "junk row\n"
                "103\t/\teditor /work/tree/deep/f\n")
            rows = retirewatch.read_process_table(table)
        self.assertEqual(len(rows), 3)
        self.assertEqual(
            retirewatch.process_refs(rows, "/work/tree"),
            [101, 103])

    def test_no_table_anywhere_reads_none(self):
        with mock.patch.object(retirewatch.os.path, "isdir",
                               return_value=False):
            self.assertIsNone(retirewatch.read_process_table())


class ConsumerScanTests(unittest.TestCase):
    def test_catalogue_and_self_are_not_consumers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cand = root / "cand"
            cand.mkdir()
            (cand / "own.py").write_text('X = "/cand"\n')
            surfaces = root / "surfaces"
            surfaces.mkdir()
            (surfaces / "INDEX.md").write_text("cand\n")
            (surfaces / "INDEX.json").write_text('{"cand": 1}\n')
            refs = retirewatch.consumer_refs(
                ["cand"], [surfaces, cand], [cand])
        self.assertEqual(refs["cand"], ([], []))


class _Out:
    def __init__(self):
        self.lines = []

    def line(self, text=""):
        self.lines.append(text)


def run_handler(**args):
    from gameright.core import sweepretire
    full = dict(paths="", main="main", no_fetch=False,
                consumer_root="", process_table="")
    full.update(args)
    ctx = SimpleNamespace(args=SimpleNamespace(**full), out=_Out())
    return sweepretire.retire_verify(ctx), ctx


class HandlerTests(RepoFixture):
    def test_no_paths_refuses(self):
        (status, fields), _ = run_handler()
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-paths")

    def test_missing_consumer_root_refuses(self):
        (status, fields), _ = run_handler(
            paths=str(self.candidate),
            consumer_root=str(self.root / "nope"))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "consumer-root-missing")

    def test_safe_specimen_passes_with_counts(self):
        git(self.candidate, "checkout", "-b", "done")
        with mock.patch("gameright.core.found._gh_json",
                        return_value=[]):
            (status, fields), ctx = run_handler(
                paths=str(self.candidate))
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["verified"], 1)
        self.assertEqual(fields["safe_to_remove"], 1)
        self.assertTrue(any("disposition: safe-to-remove" in ln
                            for ln in ctx.out.lines))


if __name__ == "__main__":
    unittest.main()
