"""Tests for the survey handoff instrument (issue #1371): the
Ledger in the skeleton, the refusal naming its sections, the
survey edits' stash, and slice open's --prompt-file."""
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import slicehandoff, sliceopen
from slicetree import _git, make_tree, make_worktree


def _fill(path: Path) -> None:
    path.write_text(
        path.read_text(encoding="utf-8").replace("TODO:", "Settled:"),
        encoding="utf-8")


class HandoffInstrumentTests(unittest.TestCase):
    def setUp(self):
        self.root = make_worktree()
        _git(self.root, "config", "user.email", "t@example.invalid")
        _git(self.root, "config", "user.name", "t")

    def _skeleton(self) -> Path:
        first = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(first.status, "PASS", first.lines)
        self.assertEqual(first.fields.get("state"), "skeleton")
        return self.root / "design" / "tasks" / "t1.md"

    def test_skeleton_carries_the_ledger_and_the_named_launcher(self):
        task_file = self._skeleton()
        text = task_file.read_text(encoding="utf-8")
        for section in slicehandoff.LEDGER_SECTIONS:
            self.assertIn(f"### {section}", text)
        self.assertIn(
            "resume: gameright slice open t1 --door core "
            "--prompt-file design/tasks/t1.md", text)

    def test_unfilled_refused_naming_the_sections(self):
        self._skeleton()
        refused = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(refused.status, "FAIL")
        joined = "\n".join(refused.lines)
        for section in slicehandoff.LEDGER_SECTIONS:
            self.assertIn(f"missing or unfilled Ledger section: {section}", joined)

    def test_one_unfilled_section_named_alone(self):
        task_file = self._skeleton()
        _fill(task_file)
        text = task_file.read_text(encoding="utf-8")
        text = text.replace("- Settled: each assumption this survey carries "
                            "that no decision settled.",
                            "- TODO: each assumption this survey carries "
                            "that no decision settled.")
        task_file.write_text(text, encoding="utf-8")
        refused = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(refused.status, "FAIL")
        joined = "\n".join(refused.lines)
        self.assertIn("missing or unfilled Ledger section: Assumptions carried", joined)
        self.assertNotIn("Decisions that were the User's", joined)

    def test_validated_stashes_survey_edits_and_prints_the_stop(self):
        task_file = self._skeleton()
        _fill(task_file)
        edited = self.root / "src" / "alpha.py"
        edited.write_text("def alpha_fn():\n    return 99\n", encoding="utf-8")
        ok = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(ok.status, "PASS", ok.lines)
        self.assertEqual(ok.fields.get("state"), "validated")
        joined = "\n".join(ok.lines)
        self.assertIn("stashed for the fresh session", joined)
        self.assertIn("--prompt-file design/tasks/t1.md", joined)
        self.assertIn("Stop here; do not implement from the survey session.", joined)
        # The edit stands in the stash, the tree is clean, the
        # handoff file itself stands outside the stash.
        self.assertIn("return 1", edited.read_text(encoding="utf-8"))
        self.assertTrue(task_file.is_file())
        stash = subprocess.run(
            ["git", "-C", str(self.root), "stash", "list"],
            capture_output=True, text=True).stdout
        self.assertIn("slice handoff: survey edits (core)", stash)

    def test_validated_clean_tree_states_nothing_stood(self):
        task_file = self._skeleton()
        _fill(task_file)
        ok = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(ok.status, "PASS", ok.lines)
        self.assertIn("none stood in this tree besides the handoff",
                      "\n".join(ok.lines))


class OpenPromptFileTests(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()
        self.target = self.root.parent / f"{self.root.name}-area1"

    def tearDown(self):
        if self.target.exists():
            subprocess.run(["git", "-C", str(self.root), "worktree", "remove", "--force", str(self.target)],
                           capture_output=True)
            subprocess.run(["git", "-C", str(self.root), "worktree", "prune"], capture_output=True)

    def _open(self, **kw):
        args = dict(area="area1", door="core", job="slice", task="", branch="",
                    path_arg="", decides=True, run="", prompt_file="")
        args.update(kw)
        return sliceopen.build_open(self.root, **args)

    def test_missing_prompt_file_refuses_before_anything_is_created(self):
        refused = self._open(prompt_file="design/tasks/nope.md")
        self.assertEqual(refused.status, "FAIL")
        self.assertEqual(refused.fields.get("error"), "no-prompt-file")
        self.assertFalse(self.target.exists())

    def test_prompt_file_stands_in_the_first_message(self):
        prompt = self.root / "design" / "tasks" / "t9.md"
        prompt.parent.mkdir(parents=True, exist_ok=True)
        prompt.write_text("# Survey handoff: t9\n\nSurvey says: build the thing.\n",
                          encoding="utf-8")
        ok = self._open(prompt_file="design/tasks/t9.md")
        self.assertEqual(ok.status, "PASS", ok.lines)
        joined = "\n".join(ok.lines)
        self.assertIn("prompt: design/tasks/t9.md carried as the first message.", joined)
        self.assertIn("Survey says: build the thing.", joined)


if __name__ == "__main__":
    unittest.main()
