import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace
from unittest import mock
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
