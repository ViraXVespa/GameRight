"""The retirement actuator's handlers (issue #1048),
``sweep retire-act`` and ``sweep retire-restore``, over
real git trees in tempdirs, in the verifier suite's
fixture shape: a safe specimen trashed by the act and
restored whole by the restore, a dirty specimen held
standing, and the input refusals. No test touches a
live workspace, a live repo or the network: git runs
against a local bare remote, the PR read's slug
derivation is fixtured to a GitHub slug, and the gh
seam is a fake.
"""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import cli, retirecollect, retirestore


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


class _Out:
    def __init__(self):
        self.lines = []

    def line(self, text=""):
        self.lines.append(text)


def run_act(**args):
    from gameright.core import sweepretireact
    full = dict(paths="", main="main", no_fetch=False,
                consumer_root="", process_table="",
                trash_root="", expiry_days=30)
    full.update(args)
    ctx = SimpleNamespace(args=SimpleNamespace(**full), out=_Out())
    return sweepretireact.retire_act(ctx), ctx


def run_restore(**args):
    from gameright.core import sweepretireact
    full = dict(id="", trash_root="")
    full.update(args)
    ctx = SimpleNamespace(args=SimpleNamespace(**full), out=_Out())
    return sweepretireact.retire_restore(ctx), ctx


class HandlerTests(unittest.TestCase):
    """A bare remote, a seed clone that pushes main, and a
    candidate clone whose origin wears the GitHub shape
    by fixture."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.remote = self.root / "remote.git"
        git_init(self.root, "init", "--bare", "-b", "main",
                 str(self.remote))
        self.seed = self.root / "seed"
        git_init(self.root, "clone", str(self.remote),
                 str(self.seed))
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
        self.store_root = self.root / "store"
        gh = mock.patch("gameright.core.found._gh_json",
                        return_value=[])
        gh.start()
        self.addCleanup(gh.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def test_safe_specimen_is_trashed_and_restored(self):
        git(self.candidate, "checkout", "-b", "done")
        (status, fields), ctx = run_act(
            paths=str(self.candidate),
            trash_root=str(self.store_root))
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["acted"], 1)
        self.assertFalse(self.candidate.exists())
        audit = [json.loads(ln) for ln in
                 (self.store_root / retirestore.AUDIT_NAME)
                 .read_text(encoding="utf-8").splitlines()]
        trash_id = audit[0]["trash_id"]
        (status, fields), _ = run_restore(
            id=trash_id, trash_root=str(self.store_root))
        self.assertEqual(status, "PASS")
        self.assertEqual(
            (self.candidate / "f.txt").read_text(
                encoding="utf-8"), "one\n")

    def test_dirty_specimen_holds_standing(self):
        (self.candidate / "f.txt").write_text("changed\n")
        (status, fields), ctx = run_act(
            paths=str(self.candidate),
            trash_root=str(self.store_root))
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["held"], 1)
        self.assertTrue(self.candidate.exists())
        self.assertTrue(any("act: held" in ln
                            for ln in ctx.out.lines))

    def test_no_paths_refuses(self):
        (status, fields), _ = run_act(
            trash_root=str(self.store_root))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-paths")

    def test_missing_consumer_root_refuses(self):
        (status, fields), _ = run_act(
            paths=str(self.candidate),
            consumer_root=str(self.root / "nope"),
            trash_root=str(self.store_root))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "consumer-root-missing")

    def test_restore_unknown_id_refuses(self):
        (status, fields), _ = run_restore(
            id="20261217-000000-" + "0" * 32,
            trash_root=str(self.store_root))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-id")

    def test_restore_no_id_refuses(self):
        (status, fields), _ = run_restore(
            trash_root=str(self.store_root))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-id")


class DispatchTests(HandlerTests):
    """The same acts driven through the real CLI dispatch
    (the argv form), so the registered commands — not
    only their handlers — carry the behaviour."""

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream,
                        log_root=self.root / "logs")
        return code, stream.getvalue().splitlines()

    def test_act_and_restore_dispatch(self):
        git(self.candidate, "checkout", "-b", "done")
        code, lines = self.run_cli(
            ["sweep", "retire-act", str(self.candidate),
             "--trash-root", str(self.store_root)])
        self.assertEqual(code, 0)
        self.assertTrue(any("RESULT PASS" in ln and "acted=1" in ln
                            for ln in lines), lines)
        self.assertFalse(self.candidate.exists())
        audit = [json.loads(ln) for ln in
                 (self.store_root / retirestore.AUDIT_NAME)
                 .read_text(encoding="utf-8").splitlines()]
        code, lines = self.run_cli(
            ["sweep", "retire-restore", audit[0]["trash_id"],
             "--trash-root", str(self.store_root)])
        self.assertEqual(code, 0)
        self.assertTrue(any("RESULT PASS" in ln for ln in lines),
                        lines)
        self.assertEqual(
            (self.candidate / "f.txt").read_text(
                encoding="utf-8"), "one\n")


if __name__ == "__main__":
    unittest.main()
