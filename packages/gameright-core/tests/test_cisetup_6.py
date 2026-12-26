from cisetupkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import __version__, cli
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    build_ci,
    detect_surfaces,
    discover_default_branch,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
    renderable_surfaces,
)
from cisetupkit import ALL_SURFACES, FULL_TREE_FILES, make_tree


class BuildTests(unittest.TestCase):
    def test_no_surfaces_is_a_plain_refusal(self):
        with make_tree({}) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-surfaces")
        self.assertTrue(any("nothing to wire into CI" in line for line in found.lines))

    def test_unreadable_declaration_fails_without_writing(self):
        with make_tree({"design/routes.yaml": "just words, no entries\n"}) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "surfaces-unreadable")

    def test_generate_writes_the_workflow(self):
        with make_tree(FULL_TREE_FILES) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        # Nine check surfaces, eight jobs: deps is reported, not
        # wired — and the report says so (issue #361). The
        # generation also carries the workflows surface its own
        # presence earns and the generated-surfaces job the
        # tree's renderable surfaces earn (issue #1307), neither
        # of which the jobs field counts.
        self.assertEqual(found.fields["jobs"], len(ALL_SURFACES) - 1)
        self.assertEqual(
            written, render_workflow(surfaces, __version__, verify=True)
        )
        self.assertTrue(any("no job was wired" in line for line in found.lines))

    def test_deps_only_tree_is_a_refusal_that_names_deps(self):
        # Issue #361: a tree whose only surface is its deps.toml
        # gets no workflow, and the refusal says why, in plain words.
        with make_tree({"deps.toml": FULL_TREE_FILES["deps.toml"]}) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-surfaces")
        self.assertTrue(any("only check surface" in line for line in found.lines))
        self.assertTrue(any("no job was wired" in line for line in found.lines))

    def test_second_run_reports_already_set_up(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertTrue(any("already set up" in line for line in found.lines))

    def test_differing_existing_workflow_is_a_refusal(self):
        files = {**FULL_TREE_FILES, WORKFLOW_REL: "name: Hand-written\n"}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            kept = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "workflow-differs")
        self.assertEqual(kept, "name: Hand-written\n")

    def test_first_recording_rewrites_the_generators_own_form(self):
        # Issue #946: a tree's CI generated while no platform
        # stood recorded is this generator's own form under the
        # unrecorded stated form. The run that records the
        # platform for the first time rewrites it under the
        # recorded stated form and names the re-stated form;
        # without the first-recording fact the same standing
        # file refuses as differing, as any differing file does.
        from datetime import date

        from gameright.core import platformfact

        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            notes = Path(root) / "SETUP_NOTES.md"
            notes.write_text(
                "# Setup notes\n\n"
                + platformfact.render_block("windows", date.today().isoformat()),
                encoding="utf-8",
            )
            refused = build_ci(Path(root))
            self.assertEqual(refused.status, "FAIL")
            self.assertEqual(refused.fields["error"], "workflow-differs")
            found = build_ci(Path(root), first_recording=True)
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("windows-latest", written)
        self.assertTrue(
            any("re-stated" in line for line in found.lines), found.lines
        )

    def test_force_overwrites_and_says_so(self):
        files = {**FULL_TREE_FILES, WORKFLOW_REL: "name: Hand-written\n"}
        with make_tree(files) as root:
            found = build_ci(Path(root), force=True)
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(
            written, render_workflow(surfaces, __version__, verify=True)
        )
        self.assertTrue(any("--force" in line for line in found.lines))

    def test_check_passes_on_a_fresh_generation(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS")

    def test_check_names_a_standing_autorender_file_as_the_leftover(self):
        # Issue #1308: the autorender workflow's authoring
        # role is retired — no generation produces the file,
        # and a standing copy is read by the check as the
        # retirement's leftover, never as drift against a
        # fresh generation.
        files = {
            **FULL_TREE_FILES,
            AUTORENDER_WORKFLOW_REL: "# the retired workflow\n",
        }
        with make_tree(files) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "autorender-retired")
        report = "\n".join(found.lines)
        self.assertIn("authoring role is retired", report)
        self.assertIn("Delete the file", report)

    def test_check_passes_with_no_autorender_file(self):
        # The retirement's standing form: a tree that never
        # carried the file, or deleted it, checks clean.
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_check_fails_on_a_missing_workflow(self):
        with make_tree(FULL_TREE_FILES) as root:
            found = build_ci(Path(root), check=True)
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "workflow-missing")

    def test_check_fails_on_a_stale_workflow(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            target = Path(root) / WORKFLOW_REL
            target.write_text(target.read_text(encoding="utf-8") + "# a hand edit\n", encoding="utf-8")
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "workflow-stale")

    def test_check_never_writes(self):
        files = {**FULL_TREE_FILES, WORKFLOW_REL: "name: Hand-written\n"}
        with make_tree(files) as root:
            build_ci(Path(root), check=True)
            kept = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(kept, "name: Hand-written\n")
