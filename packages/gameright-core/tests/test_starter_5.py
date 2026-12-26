from starterkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.starter import build_starter, classify_tree
from starterkit import DOC_AVAILABLE, snapshot


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class PostureGenerationTests(unittest.TestCase):
    """Issue #1124: the starter's generation phase takes
    the posture's own behaviour — under local-git and none
    the CI render stands down by name and no workflow files
    are written; workflow files already standing from an
    earlier github run are left standing by name, never
    compared or removed; under github the generation
    renders exactly as it always has."""

    WORKFLOWS = [
        ".github/workflows/gameright.yml",
    ]

    # The retired auto-render workflow (issue #1308): no
    # generation writes it, but a copy standing from an
    # earlier era is a workflow file of the family — the
    # posture stand-down names it left standing like the
    # rest (cisetup's CI_WORKFLOW_RELS).
    RETIRED_WORKFLOW = ".github/workflows/gameright-autorender.yml"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_local_git_laydown_renders_no_workflows(self):
        found = build_starter(self.root, source_control="local-git")
        self.assertEqual(found.status, "PASS", found.lines)
        for rel in self.WORKFLOWS:
            self.assertFalse((self.root / rel).exists(), rel)
        self.assertTrue(found.fields["ci_stood_down"])
        self.assertEqual(found.fields["ci_left_standing"], 0)
        text = "\n".join(found.lines)
        self.assertIn("The CI setup stands down", text)
        self.assertIn("local-git", text)
        self.assertIn("GitHub Actions workflows", text)
        self.assertEqual(found.fields["checks"], "5/5")

    def test_none_laydown_renders_no_workflows(self):
        found = build_starter(self.root, source_control="none")
        self.assertEqual(found.status, "PASS", found.lines)
        for rel in self.WORKFLOWS:
            self.assertFalse((self.root / rel).exists(), rel)
        self.assertTrue(found.fields["ci_stood_down"])
        text = "\n".join(found.lines)
        self.assertIn("The CI setup stands down", text)
        self.assertIn("posture is none", text)
        self.assertEqual(found.fields["checks"], "5/5")

    def test_github_laydown_renders_as_it_always_has(self):
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        for rel in self.WORKFLOWS:
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertNotIn("ci_stood_down", found.fields)
        self.assertNotIn("stands down", "\n".join(found.lines))

    def test_rerun_over_a_local_git_tree_is_idempotent(self):
        first = build_starter(self.root, source_control="local-git")
        self.assertEqual(first.status, "PASS", first.lines)
        before = snapshot(self.root)
        second = build_starter(self.root)
        self.assertEqual(second.status, "PASS", second.lines)
        # The recorded posture governs a run that names
        # nothing: the stand-down is named again and the
        # tree is byte-for-byte what the first run left.
        self.assertTrue(second.fields["ci_stood_down"])
        self.assertIn(
            "The CI setup stands down", "\n".join(second.lines))
        self.assertEqual(snapshot(self.root), before)

    def test_posture_flip_leaves_standing_workflows_untouched(self):
        first = build_starter(self.root)
        self.assertEqual(first.status, "PASS", first.lines)
        # A retired workflow standing from an earlier era
        # joins the family the stand-down leaves standing.
        retired = self.root / self.RETIRED_WORKFLOW
        retired.write_text("# from an earlier era\n", encoding="utf-8")
        standing = self.WORKFLOWS + [self.RETIRED_WORKFLOW]
        before = {
            rel: (self.root / rel).read_bytes() for rel in standing
        }
        flipped = build_starter(self.root, source_control="local-git")
        self.assertEqual(flipped.status, "PASS", flipped.lines)
        self.assertTrue(flipped.fields["ci_stood_down"])
        self.assertEqual(flipped.fields["ci_left_standing"], 2)
        text = "\n".join(flipped.lines)
        for rel in standing:
            self.assertIn(f"left standing: {rel}", text)
            self.assertEqual((self.root / rel).read_bytes(), before[rel])
        # And back: the github posture renders the checks
        # workflow again. The retired file is never
        # regenerated — and while it stands, the tree's own
        # `setup ci --check` fails on it as the retirement's
        # leftover (issue #1308: the file would error on
        # every push), so the flip back first takes the
        # check's named act and deletes it.
        blocked = build_starter(self.root, source_control="github")
        self.assertEqual(blocked.status, "FAIL", blocked.lines)
        self.assertIn(
            "error=autorender-retired", "\n".join(blocked.lines)
        )
        retired.unlink()
        back = build_starter(self.root, source_control="github")
        self.assertEqual(back.status, "PASS", back.lines)
        self.assertNotIn("ci_stood_down", back.fields)
        self.assertEqual(
            (self.root / self.WORKFLOWS[0]).read_bytes(),
            before[self.WORKFLOWS[0]],
        )
