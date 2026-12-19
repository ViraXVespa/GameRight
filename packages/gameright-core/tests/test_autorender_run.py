"""The auto-render runner's tests, on fixture git repos with
a local bare remote, never the network.

Split from test_cisetup.py (issue #337's file-cap extract).
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, cisetup, cli, generate
from gameright.core.cisetup import (
    COMMIT_MESSAGE,
    WORKFLOW_REL,
    auto_render_run,
    build_ci,
    detect_surfaces,
    render_workflow,
)
from gameright.core.registry import load_registry
from test_cisetup import FULL_TREE_FILES

CORE_SRC = (
    Path(__file__).resolve().parents[3]
    / "packages" / "gameright-core" / "src"
)


ROADMAP_YAML = (
    "milestones:\n"
    '  M1: "The first milestone"\n'
    "\n"
    "items:\n"
    "  - id: first-piece\n"
    "    title: First piece\n"
    "    milestone: M1\n"
    "    status: planned\n"
)

README_WITH_MARKERS = "# Fixture\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"

WORKFLOW_REL_PATH = ".github/workflows/gameright.yml"
WORKFLOW_ORIGINAL = "name: Fixture checks\n"
WORKFLOW_RENDERED = "name: Fixture checks, regenerated\n"


def workflow_writing_main(tree):
    """A cli.main stand-in whose roadmap render also writes
    a workflow file (issue #1185): the specimen form of a
    render whose output carries a workflow file — the same
    content on every pass, so the regeneration settles."""

    real_main = cli.main

    def writing_main(argv, **kwargs):
        code = real_main(argv, **kwargs)
        if list(argv[:3]) == ["doc", "roadmap", "render"]:
            path = tree.work / WORKFLOW_REL_PATH
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(WORKFLOW_RENDERED, encoding="utf-8")
        return code

    return writing_main


def git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


class GitTree:
    """A fixture repo on branch main, pushed to a bare remote."""

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.work = base / "work"
        self.remote = base / "remote.git"
        self.work.mkdir()
        git(self.work, "init", "-b", "main")
        for rel, text in files.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        git(self.work, "add", "-A")
        git(
            self.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Start",
        )
        git(base, "init", "--bare", "-b", "main", str(self.remote))
        git(self.work, "remote", "add", "origin", str(self.remote))
        git(self.work, "push", "origin", "main")

    def close(self):
        self._tmp.cleanup()

    def remote_subject(self):
        return git(self.remote, "log", "-1", "--format=%s", "main")

    def remote_count(self):
        return int(git(self.remote, "rev-list", "--count", "main"))


class AutoRenderRunTests(unittest.TestCase):
    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def make_git_tree(self, files):
        tree = GitTree(files)
        self._trees.append(tree)
        return tree

    def roadmap_tree(self):
        return self.make_git_tree(
            {"design/roadmap.yaml": ROADMAP_YAML, "README.md": README_WITH_MARKERS}
        )

    def test_stale_tree_is_committed_and_pushed(self):
        tree = self.roadmap_tree()
        self.assertFalse((tree.work / "ROADMAP.md").exists())
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Idempotence verified", "\n".join(found.lines))
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        self.assertTrue((tree.work / "ROADMAP.md").is_file())
        self.assertTrue((tree.work / "roadmap-badge.json").is_file())
        self.assertEqual(cisetup._changed_paths(tree.work), [])

    def test_second_run_noops_loop_safety(self):
        # The bot's own push re-triggers the workflow; the re-run
        # must produce no further commit.
        tree = self.roadmap_tree()
        first = auto_render_run(tree.work, branch="main")
        self.assertEqual(first.fields["committed"], 1)
        count = tree.remote_count()
        second = auto_render_run(tree.work)  # branch read off the checkout
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)

    def test_fresh_tree_noops(self):
        tree = self.roadmap_tree()
        stream = io.StringIO()
        code = cli.main(
            ["doc", "roadmap", "render", "--root", str(tree.work)],
            stream=stream,
            log_root=tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        git(tree.work, "add", "-A")
        git(
            tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Render by hand",
        )
        git(tree.work, "push", "origin", "main")
        count = tree.remote_count()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)

    def test_a_render_that_never_settles_fails_and_commits_nothing(self):
        # #733: the landing verification is idempotence on the
        # landed tree. A render whose second pass moves its own
        # output again is not a landing — the run FAILs and
        # commits nothing, however fresh the first pass looked.
        tree = self.roadmap_tree()
        count = tree.remote_count()
        calls = {"n": 0}
        real_main = cli.main

        def restless_main(argv, **kwargs):
            code = real_main(argv, **kwargs)
            if list(argv[:3]) == ["doc", "roadmap", "render"]:
                calls["n"] += 1
                doc = tree.work / "ROADMAP.md"
                doc.write_text(
                    doc.read_text(encoding="utf-8")
                    + f"pass {calls['n']} moved this again\n",
                    encoding="utf-8",
                )
            return code

        with mock.patch.object(cli, "main", restless_main):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "render-not-idempotent")
        joined = "\n".join(found.lines)
        self.assertIn("did not settle", joined)
        self.assertIn("unsettled: ROADMAP.md", joined)
        # Nothing committed, nothing pushed; the moved files sit
        # in the working tree, uncommitted.
        self.assertEqual(tree.remote_count(), count)
        self.assertIn("ROADMAP.md", cisetup._changed_paths(tree.work))

    def test_the_two_passes_share_one_board_snapshot(self):
        # #1257: the roadmap render derives from the live
        # board, so the run's two passes must stand on ONE
        # board — the first pass captures the board it read
        # (--board-records-out) and the second renders
        # against that snapshot (--board-records). Two live
        # reads minutes apart made the second pass move
        # surfaces the first had settled whenever an issue
        # changed state mid-run: the run failed
        # render-not-idempotent on the board's movement.
        tree = self.roadmap_tree()
        seen = []
        real_main = cli.main

        def recording_main(argv, **kwargs):
            code = real_main(argv, **kwargs)
            if list(argv[:3]) == ["doc", "roadmap", "render"]:
                seen.append(list(argv))
            return code

        with mock.patch.object(cli, "main", recording_main):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(seen), 2, seen)
        first, second = seen
        self.assertIn("--board-records-out", first)
        self.assertNotIn("--board-records", first)
        self.assertIn("--board-records", second)
        out_path = first[first.index("--board-records-out") + 1]
        in_path = second[second.index("--board-records") + 1]
        self.assertEqual(out_path, in_path)

    def test_a_workflow_carrying_render_holds_the_workflow_files(self):
        # Issue #1185: a render whose output includes a
        # workflow file lands everything else — the workflow
        # file is held out of the commit (the run's own token
        # can never push it, GH013), named in the run's
        # output, and left standing changed in the working
        # tree for the seat route.
        tree = self.make_git_tree(
            {
                "design/roadmap.yaml": ROADMAP_YAML,
                "README.md": README_WITH_MARKERS,
                WORKFLOW_REL_PATH: WORKFLOW_ORIGINAL,
            }
        )
        with mock.patch.object(cli, "main", workflow_writing_main(tree)):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(found.fields["held"], WORKFLOW_REL_PATH)
        self.assertNotIn(WORKFLOW_REL_PATH, found.fields["files"])
        joined = "\n".join(found.lines)
        self.assertIn(f"held: {WORKFLOW_REL_PATH}", joined)
        self.assertIn("seat-carried", joined)
        # The pushed commit carries the render's other
        # surfaces; the remote's workflow file is untouched.
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        self.assertEqual(
            git(tree.remote, "show", f"main:{WORKFLOW_REL_PATH}"),
            WORKFLOW_ORIGINAL.strip(),
        )
        self.assertTrue((tree.work / "ROADMAP.md").is_file())
        # The held file stands changed and uncommitted —
        # the seat route's to land.
        self.assertEqual(
            cisetup._changed_paths(tree.work), [WORKFLOW_REL_PATH]
        )

    def test_a_render_changing_only_a_workflow_file_commits_nothing(self):
        # Issue #1185: where the render's only change is a
        # workflow file, the run has nothing of its own to
        # commit — it passes, names the hold, and pushes
        # nothing.
        tree = self.make_git_tree(
            {
                "design/roadmap.yaml": ROADMAP_YAML,
                "README.md": README_WITH_MARKERS,
                WORKFLOW_REL_PATH: WORKFLOW_ORIGINAL,
            }
        )
        stream = io.StringIO()
        code = cli.main(
            ["doc", "roadmap", "render", "--root", str(tree.work)],
            stream=stream,
            log_root=tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        git(tree.work, "add", "-A")
        git(
            tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Render by hand",
        )
        git(tree.work, "push", "origin", "main")
        count = tree.remote_count()
        with mock.patch.object(cli, "main", workflow_writing_main(tree)):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["committed"], 0)
        self.assertEqual(found.fields["held"], WORKFLOW_REL_PATH)
        self.assertEqual(tree.remote_count(), count)
        self.assertIn(
            f"held: {WORKFLOW_REL_PATH}", "\n".join(found.lines)
        )
        self.assertEqual(
            cisetup._changed_paths(tree.work), [WORKFLOW_REL_PATH]
        )

    def test_dirty_tree_is_a_refusal(self):
        tree = self.roadmap_tree()
        head_before = git(tree.work, "rev-parse", "HEAD")
        (tree.work / "README.md").write_text(
            README_WITH_MARKERS + "\nUncommitted scratch.\n", encoding="utf-8"
        )
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "tree-dirty")
        self.assertEqual(git(tree.work, "rev-parse", "HEAD"), head_before)
        self.assertEqual(tree.remote_count(), 1)
        self.assertFalse((tree.work / "ROADMAP.md").exists())

    def test_tree_without_a_renderable_surface_fails_plainly(self):
        tree = self.make_git_tree({"deps.toml": FULL_TREE_FILES["deps.toml"]})
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "nothing-to-render")

    def test_module_main_dispatches_the_run(self):
        tree = self.roadmap_tree()
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cisetup.main(
                ["autorender", "--root", str(tree.work), "--branch", "main"]
            )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)


FAKE_GH = '''\
import os, sys
calls = os.environ.get("FAKE_GH_CALLS")
if calls:
    with open(calls, "a", encoding="utf-8") as fh:
        fh.write(" ".join(sys.argv[1:]) + "\\n")
args = sys.argv[1:]
if args[:1] == ["api"]:
    mode = os.environ.get("FAKE_GH_PROTECTION", "ok")
    if mode == "ok":
        print("{}")
        raise SystemExit(0)
    if mode == "missing":
        print("gh: Branch is not protected (HTTP 404)", file=sys.stderr)
        raise SystemExit(1)
    print("gh: could not read (HTTP 500)", file=sys.stderr)
    raise SystemExit(1)
if args[:2] == ["pr", "list"]:
    print(os.environ.get("FAKE_GH_PR_LIST", "[]"))
    raise SystemExit(0)
if args[:2] == ["pr", "create"]:
    if os.environ.get("FAKE_GH_PR_CREATE", "ok") == "ok":
        print("https://example.invalid/pull/7")
        raise SystemExit(0)
    print("gh: could not create the pull request", file=sys.stderr)
    raise SystemExit(1)
raise SystemExit(2)
'''

GITHUB_URL = "https://github.com/ViraXVespa/GameRight.git"


class GitHubDeliveryTests(unittest.TestCase):
    """Issue #1012: on a GitHub tree whose default branch is
    protected, the render commit is delivered as a landing-cure
    pull request from the standing cure branch; where the
    branch is not protected the direct push stands. The gh
    CLI is a fixture script on the path, the remote is the
    usual local bare repo, and the tree's GitHub slug is
    patched in (the sandbox's git wrapper strips insteadOf
    rewrites from fixture configs, so the URL-rewrite seam
    cannot stand here) — no test touches the network."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self._trees = []
        self.addCleanup(self._close_trees)
        self._bin = tempfile.TemporaryDirectory()
        self.addCleanup(self._bin.cleanup)
        gh_path = Path(self._bin.name) / "gh"
        gh_path.write_text(
            f"#!{sys.executable}\n" + FAKE_GH, encoding="utf-8"
        )
        gh_path.chmod(0o755)
        self.calls = Path(self._bin.name) / "calls.txt"

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def github_tree(self):
        tree = GitTree(
            {"design/roadmap.yaml": ROADMAP_YAML, "README.md": README_WITH_MARKERS}
        )
        self._trees.append(tree)
        return tree

    def run_gh(self, tree, **overrides):
        env = {
            "PATH": self._bin.name + os.pathsep + os.environ["PATH"],
            "FAKE_GH_CALLS": str(self.calls),
        }
        env.update(overrides)
        with mock.patch.dict(os.environ, env), mock.patch.object(
            cisetup, "_github_slug", return_value="ViraXVespa/GameRight"
        ):
            return auto_render_run(tree.work, branch="main")

    def calls_text(self):
        if not self.calls.exists():
            return ""
        return self.calls.read_text(encoding="utf-8")

    def cure_subject(self, tree):
        return git(
            tree.remote, "log", "-1", "--format=%s",
            "autorender/landing-cure",
        )

    def test_protected_branch_delivers_a_landing_cure_pr(self):
        tree = self.github_tree()
        found = self.run_gh(tree)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["delivery"], "pull-request")
        self.assertEqual(found.fields["committed"], 1)
        self.assertTrue(found.fields["pr"].endswith("/pull/7"))
        # The cure stands on the cure branch; main never moved.
        self.assertEqual(self.cure_subject(tree), COMMIT_MESSAGE)
        self.assertEqual(tree.remote_count(), 1)
        self.assertIn("pr create", self.calls_text())

    def test_an_open_cure_pr_is_updated_not_duplicated(self):
        tree = self.github_tree()
        found = self.run_gh(
            tree,
            FAKE_GH_PR_LIST='[{"number": 7, "url": "https://example.invalid/pull/7"}]',
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["delivery"], "pull-request")
        self.assertNotIn("pr create", self.calls_text())
        self.assertEqual(self.cure_subject(tree), COMMIT_MESSAGE)

    def test_a_failed_pr_create_fails_stated(self):
        tree = self.github_tree()
        found = self.run_gh(tree, FAKE_GH_PR_CREATE="fail")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "pr-open-failed")
        self.assertEqual(found.fields["stage"], "pr-create")
        # The branch state the failure names is real: the cure
        # stands pushed, with no pull request.
        self.assertEqual(self.cure_subject(tree), COMMIT_MESSAGE)

    def test_unprotected_branch_keeps_the_direct_push(self):
        tree = self.github_tree()
        found = self.run_gh(tree, FAKE_GH_PROTECTION="missing")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["committed"], 1)
        self.assertNotIn("delivery", found.fields)
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        self.assertNotIn("pr create", self.calls_text())

    def test_a_gh006_refusal_falls_back_to_the_pr_route(self):
        # The protection read fails (unknown), and the direct
        # push is refused with GitHub's protection text: the
        # refusal is simulated at the git-runner boundary (the
        # sandbox's git wrapper never runs repo hooks, so a
        # pre-receive specimen cannot stand here); every other
        # git act, the cure push included, runs for real.
        tree = self.github_tree()
        real_git = cisetup._git

        def refusing_git(root, *argv):
            if argv[:2] == ("push", "origin") and argv[-1] == (
                "HEAD:refs/heads/main"
            ):
                return (
                    1,
                    "",
                    "remote: GH006: Protected branch update "
                    "failed for refs/heads/main",
                )
            return real_git(root, *argv)

        env = {
            "PATH": self._bin.name + os.pathsep + os.environ["PATH"],
            "FAKE_GH_CALLS": str(self.calls),
            "FAKE_GH_PROTECTION": "error",
        }
        with mock.patch.dict(os.environ, env), mock.patch.object(
            cisetup, "_github_slug", return_value="ViraXVespa/GameRight"
        ), mock.patch.object(cisetup, "_git", refusing_git):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["delivery"], "pull-request")
        self.assertEqual(self.cure_subject(tree), COMMIT_MESSAGE)
        self.assertEqual(tree.remote_count(), 1)

    def test_a_workflow_carrying_render_names_held_files_in_the_pr(self):
        # Issue #1185: on the pull-request route the held
        # workflow files are named in the run's lines and in
        # the pull request's body (the fake gh records its
        # argv, body included), and the cure branch's commit
        # does not carry them.
        tree = GitTree(
            {
                "design/roadmap.yaml": ROADMAP_YAML,
                "README.md": README_WITH_MARKERS,
                WORKFLOW_REL_PATH: WORKFLOW_ORIGINAL,
            }
        )
        self._trees.append(tree)
        env = {
            "PATH": self._bin.name + os.pathsep + os.environ["PATH"],
            "FAKE_GH_CALLS": str(self.calls),
        }
        with mock.patch.dict(os.environ, env), mock.patch.object(
            cisetup, "_github_slug", return_value="ViraXVespa/GameRight"
        ), mock.patch.object(cli, "main", workflow_writing_main(tree)):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["delivery"], "pull-request")
        self.assertEqual(found.fields["held"], WORKFLOW_REL_PATH)
        self.assertIn(
            f"held: {WORKFLOW_REL_PATH}", "\n".join(found.lines)
        )
        calls = self.calls_text()
        self.assertIn("pr create", calls)
        self.assertIn("Held out of this delivery", calls)
        self.assertIn(WORKFLOW_REL_PATH, calls)
        # The cure branch carries the render without the
        # workflow file: its committed copy is the original.
        self.assertEqual(
            git(
                tree.remote,
                "show",
                f"autorender/landing-cure:{WORKFLOW_REL_PATH}",
            ),
            WORKFLOW_ORIGINAL.strip(),
        )
        self.assertEqual(self.cure_subject(tree), COMMIT_MESSAGE)

    def test_a_gh013_refusal_is_named_and_never_falls_back(self):
        # Issue #1185: a direct push refused with the
        # workflows-permission text fails under its own
        # named class — the refusal and the seat route
        # stated — and is NOT routed to the cure branch: the
        # cure push carries the same identity, so the
        # fallback cannot cure this refusal. Simulated at
        # the git-runner boundary, like the GH006 specimen.
        tree = self.github_tree()
        real_git = cisetup._git

        def refusing_git(root, *argv):
            if argv[:2] == ("push", "origin") and argv[-1] == (
                "HEAD:refs/heads/main"
            ):
                return (
                    1,
                    "",
                    "remote: refusing to allow a GitHub App to "
                    "create or update workflow "
                    "`.github/workflows/gameright.yml` without "
                    "`workflows` permission",
                )
            return real_git(root, *argv)

        env = {
            "PATH": self._bin.name + os.pathsep + os.environ["PATH"],
            "FAKE_GH_CALLS": str(self.calls),
            "FAKE_GH_PROTECTION": "error",
        }
        with mock.patch.dict(os.environ, env), mock.patch.object(
            cisetup, "_github_slug", return_value="ViraXVespa/GameRight"
        ), mock.patch.object(cisetup, "_git", refusing_git):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "push-refused-workflows")
        joined = "\n".join(found.lines)
        self.assertIn("GH013", joined)
        self.assertIn("seat-carried", joined)
        self.assertNotIn("pr create", self.calls_text())
        self.assertEqual(tree.remote_count(), 1)

    def test_a_gh013_refusal_on_the_cure_push_is_named(self):
        # Issue #1185: the same named class on the cure
        # branch's own push — a workflow file that reached
        # the push by a route outside the split is named as
        # what it is, not as a bare pr-open failure.
        tree = self.github_tree()
        real_git = cisetup._git

        def refusing_git(root, *argv):
            if argv[:2] == ("push", "--force"):
                return (
                    1,
                    "",
                    "remote: refusing to allow a GitHub App to "
                    "create or update workflow "
                    "`.github/workflows/gameright.yml` without "
                    "`workflows` permission",
                )
            return real_git(root, *argv)

        env = {
            "PATH": self._bin.name + os.pathsep + os.environ["PATH"],
            "FAKE_GH_CALLS": str(self.calls),
        }
        with mock.patch.dict(os.environ, env), mock.patch.object(
            cisetup, "_github_slug", return_value="ViraXVespa/GameRight"
        ), mock.patch.object(cisetup, "_git", refusing_git):
            found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "push-refused-workflows")
        self.assertEqual(found.fields["stage"], "cure-push")
        self.assertIn("GH013", "\n".join(found.lines))


class GitHubSlugTests(unittest.TestCase):
    """The slug read behind issue #1012's delivery: GitHub
    origin forms parse, everything else keeps the plain form."""

    def setUp(self):
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def tree_with_url(self, url):
        tree = GitTree({"deps.toml": FULL_TREE_FILES["deps.toml"]})
        self._trees.append(tree)
        if url is not None:
            git(tree.work, "remote", "set-url", "origin", url)
        return tree

    def test_https_and_ssh_forms_parse(self):
        for url in (
            "https://github.com/ViraXVespa/GameRight.git",
            "https://github.com/ViraXVespa/GameRight",
            "git@github.com:ViraXVespa/GameRight.git",
            "ssh://git@github.com/ViraXVespa/GameRight.git",
        ):
            tree = self.tree_with_url(url)
            self.assertEqual(
                cisetup._github_slug(tree.work), "ViraXVespa/GameRight", url
            )

    def test_non_github_and_local_origins_do_not_parse(self):
        for url in (
            "https://gitlab.com/ViraXVespa/GameRight.git",
            "https://github.com/ViraXVespa/GameRight/extra.git",
        ):
            tree = self.tree_with_url(url)
            self.assertIsNone(cisetup._github_slug(tree.work), url)
        tree = self.tree_with_url(None)  # the fixture's local path
        self.assertIsNone(cisetup._github_slug(tree.work))


class RegistryRenderRunTests(unittest.TestCase):
    """Issue #732: in the registry's own source tree, the
    auto-render regenerates the registry surfaces at landing —
    from the tree's own code — and commits them back; a second
    run no-ops (the regeneration is idempotent). The fixture
    carries the real core sources, copied and committed the way
    the real tree carries them, with the surfaces starting
    stale."""

    def setUp(self):
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def registry_tree(self):
        tree = GitTree(
            {
                ".gitignore": "__pycache__/\n",
                "deps.toml": FULL_TREE_FILES["deps.toml"],
                "generated/catalog.md": "stale catalog\n",
                "generated/mcp_tools.json": "stale tools\n",
            }
        )
        self._trees.append(tree)
        shutil.copytree(
            CORE_SRC, tree.work / "packages" / "gameright-core" / "src"
        )
        git(tree.work, "add", "-A")
        git(
            tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Carry the registry source",
        )
        git(tree.work, "push", "origin", "main")
        return tree

    def test_stale_registry_surfaces_are_regenerated_and_committed(self):
        tree = self.registry_tree()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["renders"], "registry")
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        # The committed surfaces are the tree's own generator's
        # render of this environment's registry, verified clean:
        # nothing stale remains, and the stamp names the
        # registry they were generated from.
        self.assertEqual(generate.stale_files(tree.work, load_registry()), [])
        stamp = generate.file_stamp(
            generate.CATALOG_FILE,
            (tree.work / "generated" / generate.CATALOG_FILE).read_text(
                encoding="utf-8"
            ),
        )
        self.assertEqual(
            stamp["registry_sha256"],
            generate.registry_fingerprint(load_registry()),
        )
        self.assertEqual(cisetup._changed_paths(tree.work), [])



CODE_MAP_STALE = (
    "# Live code map\n\n"
    "| System | Live files |\n"
    "|--------|------------|\n"
    "| Alpha | `scripts/a.gd` |\n"
)


class CodeMapRenderRunTests(unittest.TestCase):
    """Issue #734: the auto-render keeps the code map's ticks
    fresh on the default branch — a stale map is synced and
    committed back, and the bot's own push re-running the
    workflow no-ops."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc code-map" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def make_git_tree(self, files):
        tree = GitTree(files)
        self._trees.append(tree)
        return tree

    def test_a_stale_map_is_synced_committed_and_pushed(self):
        tree = self.make_git_tree(
            {
                "design/code-map.md": CODE_MAP_STALE,
                "scripts/a.gd": "extends Node\n",
                "scripts/a2.gd": "extends Node\n",
            }
        )
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(found.fields["renders"], "code-map")
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        text = (tree.work / "design" / "code-map.md").read_text(encoding="utf-8")
        self.assertIn("`a2.gd`", text)
        self.assertEqual(cisetup._changed_paths(tree.work), [])
        # The re-run over the bot's own push no-ops.
        count = tree.remote_count()
        second = auto_render_run(tree.work, branch="main")
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)


FAKE_SHOWCASE = (
    "import sys\n"
    "from pathlib import Path\n"
    "\n"
    "args = sys.argv[1:]\n"
    "root = Path(args[args.index('--root') + 1])\n"
    "text = (root / 'source.txt').read_text(encoding='utf-8')\n"
    "site = root / 'site'\n"
    "site.mkdir(exist_ok=True)\n"
    "(site / 'index.html').write_text(text, encoding='utf-8')\n"
)

RESTLESS_SHOWCASE = (
    "import sys\n"
    "from pathlib import Path\n"
    "\n"
    "args = sys.argv[1:]\n"
    "root = Path(args[args.index('--root') + 1])\n"
    "counter = root / '.render-count'\n"
    "n = int(counter.read_text(encoding='utf-8')) if counter.is_file() else 0\n"
    "counter.write_text(str(n + 1), encoding='utf-8')\n"
    "site = root / 'site'\n"
    "site.mkdir(exist_ok=True)\n"
    "(site / 'index.html').write_text(f'pass {n}\\n', encoding='utf-8')\n"
)

FAILING_SHOWCASE = (
    "import sys\n"
    "\n"
    "print('the framing names a command the catalog does not have')\n"
    "sys.exit(3)\n"
)


class ShowcaseRenderRunTests(unittest.TestCase):
    """Issue #736: the auto-render keeps the showcase site fresh
    on the default branch — the tree's own tools/showcase.py is
    the render, run under the same double-render idempotence law
    as the CLI renders. The fixture scripts stand in for the
    generator: deterministic ones settle, a restless one does
    not, a failing one names itself."""

    def setUp(self):
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def make_git_tree(self, files):
        tree = GitTree(files)
        self._trees.append(tree)
        return tree

    def showcase_tree(self, script=FAKE_SHOWCASE):
        return self.make_git_tree(
            {
                "tools/showcase.py": script,
                "site/index.html": "stale\n",
                "source.txt": "fresh\n",
            }
        )

    def test_a_stale_site_is_regenerated_committed_and_pushed(self):
        tree = self.showcase_tree()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Idempotence verified", "\n".join(found.lines))
        self.assertEqual(found.fields["renders"], "showcase")
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        self.assertEqual(
            (tree.work / "site" / "index.html").read_text(encoding="utf-8"),
            "fresh\n",
        )
        self.assertEqual(cisetup._changed_paths(tree.work), [])
        # The re-run over the bot's own push no-ops.
        count = tree.remote_count()
        second = auto_render_run(tree.work, branch="main")
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)

    def test_a_script_that_never_settles_fails_and_commits_nothing(self):
        tree = self.showcase_tree(script=RESTLESS_SHOWCASE)
        count = tree.remote_count()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "render-not-idempotent")
        self.assertIn("site/index.html", found.fields["files"])
        self.assertEqual(tree.remote_count(), count)

    def test_a_failing_script_is_named_with_its_output(self):
        tree = self.showcase_tree(script=FAILING_SHOWCASE)
        count = tree.remote_count()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "render-failed")
        self.assertEqual(found.fields["surface"], "showcase")
        joined = "\n".join(found.lines)
        self.assertIn("`python3 tools/showcase.py` did not succeed", joined)
        self.assertIn("the framing names a command", joined)
        self.assertEqual(tree.remote_count(), count)


FAKE_RECORDER = (
    "from pathlib import Path\n"
    "\n"
    "results = Path(__file__).resolve().parent.parent / 'results'\n"
    "rows = (results / 'rows.jsonl').read_text(encoding='utf-8').splitlines()\n"
    "(results / 'SUMMARY.md').write_text(\n"
    "    f'{len(rows)} row(s)\\n', encoding='utf-8')\n"
)

RESTLESS_RECORDER = (
    "from pathlib import Path\n"
    "\n"
    "results = Path(__file__).resolve().parent.parent / 'results'\n"
    "counter = results / '.render-count'\n"
    "n = int(counter.read_text(encoding='utf-8')) if counter.is_file() else 0\n"
    "counter.write_text(str(n + 1), encoding='utf-8')\n"
    "(results / 'SUMMARY.md').write_text(f'pass {n}\\n', encoding='utf-8')\n"
)

FAILING_RECORDER = (
    "import sys\n"
    "\n"
    "print('the rows file names a fixture the tree does not carry')\n"
    "sys.exit(3)\n"
)


class BenchmarkRenderRunTests(unittest.TestCase):
    """Issue #739: the auto-render keeps the benchmark
    summaries fresh on the default branch — the tree's own
    recorders are the render, run under the same
    double-render idempotence law as the other script
    renders. The fixture recorders stand in for the real
    ones: deterministic ones settle, a restless one does
    not, a failing one names itself."""

    def setUp(self):
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def make_git_tree(self, files):
        tree = GitTree(files)
        self._trees.append(tree)
        return tree

    def benchmark_tree(self, script=FAKE_RECORDER):
        return self.make_git_tree(
            {
                "benchmarks/runner/record.py": script,
                "benchmarks/results/rows.jsonl": '{"run": 1}\n{"run": 2}\n',
                "benchmarks/results/SUMMARY.md": "stale\n",
            }
        )

    def test_stale_summaries_are_rerendered_committed_and_pushed(self):
        tree = self.benchmark_tree()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Idempotence verified", "\n".join(found.lines))
        self.assertEqual(found.fields["renders"], "benchmark-summaries")
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        self.assertEqual(
            (tree.work / "benchmarks" / "results" / "SUMMARY.md").read_text(
                encoding="utf-8"
            ),
            "2 row(s)\n",
        )
        self.assertEqual(cisetup._changed_paths(tree.work), [])
        # The re-run over the bot's own push no-ops.
        count = tree.remote_count()
        second = auto_render_run(tree.work, branch="main")
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)

    def test_a_recorder_that_never_settles_fails_and_commits_nothing(self):
        tree = self.benchmark_tree(script=RESTLESS_RECORDER)
        count = tree.remote_count()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "render-not-idempotent")
        self.assertIn("benchmarks/results/SUMMARY.md", found.fields["files"])
        self.assertEqual(tree.remote_count(), count)

    def test_a_failing_recorder_is_named_with_its_output(self):
        tree = self.benchmark_tree(script=FAILING_RECORDER)
        count = tree.remote_count()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "render-failed")
        self.assertEqual(found.fields["surface"], "benchmark-summaries")
        joined = "\n".join(found.lines)
        self.assertIn("did not succeed", joined)
        self.assertIn("names a fixture the tree does not carry", joined)
        self.assertEqual(tree.remote_count(), count)


class WorkflowsRenderRunTests(unittest.TestCase):
    """Issue #738: the auto-render regenerates the generated
    CI workflows at landing — from the tree's own generator —
    and commits them back; a second run no-ops (the
    regeneration is idempotent). The fixture carries the real
    core sources, copied and committed the way the real tree
    carries them, with the checks workflow starting stale."""

    def setUp(self):
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def workflows_tree(self):
        # The fixture rides the registry fixture's shape —
        # core-native surfaces only, so the run's renders
        # (the registry's tree-code render, the workflows'
        # tree-generator render) succeed in every install
        # leg, the core-only one included. The root deps
        # manifest is core's own, read from the copied
        # sources: in a real checkout the root manifest IS
        # core's bundled manifest, and generation now
        # merges the tree's manifests for the affected-tests
        # provisioning (issue #907), under the agreement
        # rules that refuse two declarations of one dep
        # that structurally disagree.
        core_manifest = (
            CORE_SRC / "gameright" / "core" / "data" / "deps.toml"
        ).read_text(encoding="utf-8")
        tree = GitTree(
            {
                ".gitignore": "__pycache__/\n",
                "CHANGELOG.md": FULL_TREE_FILES["CHANGELOG.md"],
                "deps.toml": core_manifest,
                "generated/catalog.md": "stale catalog\n",
                "generated/mcp_tools.json": "stale tools\n",
            }
        )
        self._trees.append(tree)
        shutil.copytree(
            CORE_SRC, tree.work / "packages" / "gameright-core" / "src"
        )
        found = build_ci(tree.work, auto_render=True)
        self.assertEqual(found.status, "PASS", found.lines)
        git(tree.work, "add", "-A")
        git(
            tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Carry the generated pair",
        )
        git(tree.work, "push", "origin", "main")
        checks = tree.work / WORKFLOW_REL
        checks.write_text("name: Stale\n", encoding="utf-8")
        git(tree.work, "add", "-A")
        git(
            tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "A check-set change, workflows left stale",
        )
        git(tree.work, "push", "origin", "main")
        return tree

    def test_stale_workflows_are_regenerated_and_committed(self):
        tree = self.workflows_tree()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("workflows", found.fields["renders"].split(","))
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        # The regenerated checks workflow is the tree's own
        # generator's fresh generation of the tree's check
        # surfaces, verified clean in the working tree —
        # and, since issue #1185, it is HELD there: the run
        # never pushes a workflow file (GH013), so the
        # commit carries the run's other surfaces and the
        # workflow file stands changed for the seat route.
        surfaces, _ = detect_surfaces(tree.work)
        self.assertEqual(
            (tree.work / WORKFLOW_REL).read_text(encoding="utf-8"),
            render_workflow(surfaces, __version__),
        )
        self.assertEqual(found.fields["held"], WORKFLOW_REL)
        self.assertEqual(cisetup._changed_paths(tree.work), [WORKFLOW_REL])
        # The remote's committed workflow file is still the
        # stale one: nothing of it was pushed.
        self.assertEqual(
            git(tree.remote, "show", f"main:{WORKFLOW_REL}"),
            "name: Stale",
        )

    def test_second_run_noops_the_regeneration_is_idempotent(self):
        tree = self.workflows_tree()
        first = auto_render_run(tree.work, branch="main")
        self.assertEqual(first.fields["committed"], 1)
        # The seat route lands the held workflow file whole
        # (issue #1185's two-step form): a worker commits
        # the regenerated file under an identity that holds
        # the right, and the tree is fresh for the next run.
        git(tree.work, "add", "-A")
        git(
            tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Seat-carried regeneration",
        )
        git(tree.work, "push", "origin", "main")
        count = tree.remote_count()
        second = auto_render_run(tree.work, branch="main")
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)


if __name__ == "__main__":
    unittest.main()
