from commitrenderkit import *  # noqa: F401,F403
import io
import os
import shutil
import unittest
from pathlib import Path
from gameright.core import cli, commitrender
from gameright.core.commitrender import (
    commit_render_run,
    install_hook,
    verify_generated,
)
from gameright.core.registry import load_registry
from commitrenderkit import PACKAGES, git, plain_tree, roadmap_tree, roadmap_yaml


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tree = plain_tree()
        self.addCleanup(self.tree.close)

    def test_install_writes_the_generated_shim(self):
        found = install_hook(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        hook = self.tree.hook_path()
        self.assertTrue(hook.is_file())
        text = hook.read_text(encoding="utf-8")
        self.assertIn("gameright.core.commitrender pre-commit", text)
        self.assertIn(commitrender.HOOK_MARKER, text)
        self.assertTrue(os.access(hook, os.X_OK))
        # GR #2027: the plain tree's only surface is the
        # roadmap, which renders at the merge — the hook
        # covers no surface in this tree, and the report
        # names the merge-rendered surfaces as standing
        # outside its set.
        self.assertEqual(found.fields["surfaces"], "")
        self.assertTrue(
            any("stand outside the hook's set" in line for line in found.lines),
            found.lines,
        )

    def test_install_is_idempotent_and_check_reads_no_drift(self):
        install_hook(self.tree.work)
        first = self.tree.hook_path().read_text(encoding="utf-8")
        again = install_hook(self.tree.work)
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual(self.tree.hook_path().read_text(encoding="utf-8"), first)
        check = install_hook(self.tree.work, check=True)
        self.assertEqual(check.status, "PASS", check.lines)

    def test_check_names_a_missing_and_a_drifted_hook(self):
        missing = install_hook(self.tree.work, check=True)
        self.assertEqual(missing.status, "FAIL")
        self.assertEqual(missing.fields["error"], "hook-missing")
        install_hook(self.tree.work)
        hook = self.tree.hook_path()
        hook.write_text(hook.read_text(encoding="utf-8") + "# edited\n", encoding="utf-8", newline="\n")
        drifted = install_hook(self.tree.work, check=True)
        self.assertEqual(drifted.status, "FAIL")
        self.assertEqual(drifted.fields["error"], "hook-drifted")

    def test_a_foreign_hook_is_never_overwritten_or_removed(self):
        hook = self.tree.hook_path()
        hook.write_text("#!/bin/sh\necho mine\n", encoding="utf-8", newline="\n")
        refused = install_hook(self.tree.work)
        self.assertEqual(refused.status, "FAIL")
        self.assertEqual(refused.fields["error"], "hook-foreign")
        self.assertEqual(hook.read_text(encoding="utf-8"), "#!/bin/sh\necho mine\n")
        removed = install_hook(self.tree.work, uninstall=True)
        self.assertEqual(removed.status, "PASS", removed.lines)
        self.assertEqual(hook.read_text(encoding="utf-8"), "#!/bin/sh\necho mine\n")

    def test_uninstall_removes_only_ours(self):
        install_hook(self.tree.work)
        removed = install_hook(self.tree.work, uninstall=True)
        self.assertEqual(removed.status, "PASS", removed.lines)
        self.assertFalse(self.tree.hook_path().exists())

    def test_install_and_check_through_the_cli(self):
        stream = io.StringIO()
        code = cli.main(
            ["setup", "hooks", "--root", str(self.tree.work)],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertTrue(self.tree.hook_path().is_file())
        stream = io.StringIO()
        code = cli.main(
            ["setup", "hooks", "--check", "--root", str(self.tree.work)],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())


class HookActTests(unittest.TestCase):
    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.tree = roadmap_tree()
        self.addCleanup(self.tree.close)

    def stage(self, rel, text):
        (self.tree.work / rel).write_text(text, encoding="utf-8", newline="\n")
        git(self.tree.work, "add", "--", rel)

    def test_an_ordinary_commit_passes_with_nothing_triggered(self):
        self.stage("notes.txt", "alpha\nbeta\ngamma\ndelta\n")
        found = commit_render_run(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["triggered"], 0)
        self.assertEqual(self.tree.staged(), ["notes.txt"])

    def test_a_roadmap_commit_carries_no_rendered_surface(self):
        # GR #2027: the roadmap renders at the merge, so a
        # commit touching its source triggers no regeneration
        # — the commit carries the source alone, and the
        # rendered copy stands exactly as it was, for the
        # merge act to re-render on the merged tree. (Before
        # the decoupling this act regenerated ROADMAP.md and
        # the README progress block into the same commit.)
        self.stage(
            "design/roadmap.yaml", roadmap_yaml("First piece, renamed", "done")
        )
        found = commit_render_run(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["triggered"], 0)
        self.assertEqual(self.tree.staged(), ["design/roadmap.yaml"])
        rendered = (self.tree.work / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertNotIn("First piece, renamed", rendered)
        before = self.tree.commit_count()
        git(
            self.tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-q", "-m", "Rename the piece",
        )
        self.assertEqual(self.tree.commit_count(), before + 1)
        shown = git(self.tree.work, "show", "--name-only", "--format=", "HEAD").stdout
        self.assertIn("design/roadmap.yaml", shown)
        self.assertNotIn("ROADMAP.md", shown)

    def test_an_unstaged_roadmap_input_no_longer_refuses(self):
        # The unstaged-input refusal guarded a render the
        # hook no longer runs for this surface: nothing is
        # triggered, nothing would be baked in, and the act
        # passes. (The refusal itself stands over the
        # branch-rendered surfaces — the baselines witness
        # in test_commitrender_3.)
        self.stage("design/roadmap.yaml", roadmap_yaml("First piece, renamed"))
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("First piece, renamed again"), encoding="utf-8", newline="\n"
        )
        found = commit_render_run(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["triggered"], 0)

    def test_the_installed_hook_runs_inside_a_real_commit(self):
        install_hook(self.tree.work)
        # This VM's git wrapper moves a repository hooks
        # directory aside before git starts and preserves a
        # caller-named hooks path as the caller's own choice:
        # the installed hook's bytes are copied out before any
        # git call can move them, and the commit names that
        # copy — git itself fires the shim, which is the act
        # under test. On an unguarded git the same commit
        # fires the hook in place.
        outside = Path(self.tree._tmp.name) / "hooks-outside"
        shutil.copytree(self.tree.work / ".git" / "hooks", outside)
        self.stage(
            "design/roadmap.yaml", roadmap_yaml("First piece, renamed", "done")
        )
        env = dict(os.environ)
        srcs = [str(p / "src") for p in sorted(PACKAGES.glob("gameright-*"))]
        srcs.append(str(PACKAGES.parent / "src"))
        env["PYTHONPATH"] = os.pathsep.join(srcs + [env.get("PYTHONPATH", "")])
        proc = git(
            self.tree.work,
            "-c", f"core.hooksPath={outside}",
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Rename the piece",
            check=False,
            env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        shown = git(self.tree.work, "show", "--name-only", "--format=", "HEAD").stdout
        # The hook fired and passed the commit through: the
        # roadmap renders at the merge (GR #2027), so the
        # commit carries the source alone.
        self.assertIn("design/roadmap.yaml", shown)
        self.assertNotIn("ROADMAP.md", shown)

    def test_a_bypassed_commit_is_caught_by_the_standing_roadmap_check(self):
        self.stage("design/roadmap.yaml", roadmap_yaml("First piece, renamed"))
        git(
            self.tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-q", "--no-verify", "-m", "Rename without regenerating",
        )
        stream = io.StringIO()
        code = cli.main(
            ["doc", "roadmap", "check", "--root", str(self.tree.work)],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertNotEqual(code, 0, stream.getvalue())
