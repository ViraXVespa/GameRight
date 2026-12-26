from flowstepskit import *  # noqa: F401,F403
import hashlib
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli, definitions, flowrun, flowsteps, mcp
from flowstepskit import APPROACH, ASSEMBLY, DIFF, EXPECTED_FILES, RECORDED_APPROACH, RECORDED_DIFF, deposit, entry_of, record_of, run_gather, run_step, write_tree


class RecordSchemaTests(unittest.TestCase):
    def test_the_record_accumulates_one_entry_per_step(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            run_step(root, "understand", agent_executor=deposit(APPROACH))
            run_step(root, "implement", agent_executor=deposit(DIFF))
            record = record_of(root)
            self.assertEqual(
                [item["step"] for item in record["steps"]],
                ["gather", "understand", "implement"])
            for key in ("run", "declaration", "tree", "task", "started"):
                self.assertIn(key, record)

    def test_a_step_entry_carries_the_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            run_step(root, "understand", agent_executor=deposit(APPROACH))
            entry = entry_of(root, "understand")
            for key in ("step", "owner", "kind", "arm", "language",
                        "state", "at", "detail", "artefacts"):
                self.assertIn(key, entry)
            self.assertEqual(entry["owner"], "harness")
            self.assertEqual(entry["kind"], "agent")
            self.assertEqual(entry["arm"], "agent")
            sealed = entry["artefacts"]["approach"]
            data = (root / sealed["path"]).read_bytes()
            self.assertEqual(sealed["sha256"],
                             hashlib.sha256(data).hexdigest())
            self.assertEqual(sealed["bytes"], len(data))

    def test_an_awaiting_entry_carries_the_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            run_gather(root)
            run_step(root, "understand")
            entry = entry_of(root, "understand")
            assignment = entry["assignment"]
            for key in ("language", "language_text", "artefact", "inputs"):
                self.assertIn(key, assignment)
            # The record round-trips as JSON (it did — it was
            # read back), and the language text in it is the
            # bundled file's text as rendered under the
            # tree's recorded settings (issue #1439): this
            # tree records none, so the render is the stated
            # default's form — the governed step stands out,
            # no marker stands in.
            from gameright.core import skillsettings

            bundled = (
                Path(flowsteps.__file__).parent.parent / "data" / "skills"
                / "flow-understand.md"
            ).read_text(encoding="utf-8-sig")
            expected, _applied = skillsettings.render_text(
                bundled, {"understand_web_search": False})
            self.assertEqual(assignment["language_text"], expected)
            self.assertNotIn("gameright-setting",
                             assignment["language_text"])

    def test_the_assignment_renders_the_tree_recorded_setting(self):
        # Issue #1439: a tree recording the Understand
        # web-search setting on hands its session the
        # language with the search step standing in it.
        from gameright.core import scenarioprofile

        with tempfile.TemporaryDirectory() as tmp:
            root = write_tree(Path(tmp), ASSEMBLY)
            block = scenarioprofile.render_block(
                None, "2026-12-19",
                scenarioprofile.Posture(
                    "github", False,
                    understand_web_search=True))
            (root / "SETUP_NOTES.md").write_text(
                "# Setup notes\n\n" + block + "\n",
                encoding="utf-8")
            run_gather(root)
            run_step(root, "understand")
            entry = entry_of(root, "understand")
            text = entry["assignment"]["language_text"]
            self.assertIn("run a web search for prior art", text)
            self.assertNotIn("gameright-setting", text)


class ImplementReplayTests(unittest.TestCase):
    """The §8 I fixtures: a recorded approach and a recorded
    diff, replayed through stub sessions — the record seals
    the recorded bytes, and the diff names the files the
    recorded approach put in scope."""

    def replay(self, tmp: str) -> tuple[Path, dict]:
        root = write_tree(Path(tmp), ASSEMBLY)
        run_gather(root)
        run_step(root, "understand",
                 agent_executor=deposit(RECORDED_APPROACH))
        status, _l, fields, _r = run_step(
            root, "implement", agent_executor=deposit(RECORDED_DIFF))
        self.assertEqual(status, "PASS")
        return root, fields

    def test_the_recorded_diff_seals_byte_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            _root, fields = self.replay(tmp)
            self.assertEqual(
                fields["sha256"],
                hashlib.sha256(
                    RECORDED_DIFF.encode("utf-8")).hexdigest())

    def test_the_diff_names_the_approach_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, _fields = self.replay(tmp)
            text = (root / "flow-runs" / "run1"
                    / "diff.patch").read_text(encoding="utf-8")
            for name in EXPECTED_FILES:
                self.assertIn(f"diff --git a/{name} b/{name}", text)
                self.assertIn(name, RECORDED_APPROACH)

    def test_the_replay_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            _r1, first = self.replay(tmp)
        with tempfile.TemporaryDirectory() as tmp:
            _r2, second = self.replay(tmp)
        self.assertEqual(first["sha256"], second["sha256"])
        self.assertEqual(first["bytes"], second["bytes"])
