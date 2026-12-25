from shotkit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.godot_shot.flows import (
    bake_stamp,
    build_bake_check,
    build_flows,
    build_gaps,
)
from shotkit import make_game_tree


class GapsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_game_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_gap_is_info_and_strict_fails(self):
        found = build_gaps(self.root)  # ui:gear has no flow
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["gaps"], 1)
        self.assertEqual(build_gaps(self.root, strict=True).status, "FAIL")

    def test_flow_problems_fail(self):
        (self.root / "tools/data/shot-flows/broken.json").write_text(
            json.dumps({"name": "broken", "covers": ["ui:nope"], "steps": []}),
            encoding="utf-8",
        )
        found = build_gaps(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 3)  # no shot, no assert, bad cover

    def test_no_states_file_is_info(self):
        empty = Path(self._tmp.name) / "elsewhere"
        empty.mkdir()
        self.assertEqual(build_gaps(empty).status, "INFO")

    def _gaps_with_sources(self, sources):
        (self.root / "tools/data/shot-flows/states.json").write_text(
            json.dumps({"sources": sources, "ignore": {}}), encoding="utf-8"
        )
        return build_gaps(self.root)

    def test_source_missing_glob_is_a_problem_not_a_traceback(self):
        found = self._gaps_with_sources([{"regex": 'mode\\s*=\\s*"(\\w+)"'}])
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 1)
        self.assertIn('"glob" is None', "\n".join(found.lines))

    def test_source_missing_regex_is_a_problem_not_a_traceback(self):
        found = self._gaps_with_sources([{"glob": "scripts/ui/**/*.gd"}])
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 1)
        self.assertIn('"regex" is None', "\n".join(found.lines))

    def test_source_uncompilable_regex_fails_instead_of_vanishing(self):
        # Before: the source was silently dropped and the verdict was
        # a green PASS over zero states.
        found = self._gaps_with_sources(
            [{"glob": "scripts/ui/**/*.gd", "regex": "[bad("}])
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 1)
        self.assertIn("does not compile", "\n".join(found.lines))

    def test_source_wrong_typed_glob_is_a_problem(self):
        found = self._gaps_with_sources(
            [{"glob": 5, "regex": 'mode\\s*=\\s*"(\\w+)"'}])
        self.assertEqual(found.status, "FAIL")
        self.assertIn('"glob" is 5', "\n".join(found.lines))

    def test_source_regex_without_a_group_is_a_problem(self):
        found = self._gaps_with_sources(
            [{"glob": "scripts/ui/**/*.gd", "regex": "mode"}])
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no capture group", "\n".join(found.lines))

    def test_flows_survey(self):
        found = build_flows(self.root)
        self.assertEqual(found.fields["flows"], 1)
        self.assertIn("pause: shots=1 asserts=1 covers=1", "\n".join(found.lines))

    def test_flows_dispatches_through_the_cli(self):
        # Issue #310: the command itself, not only build_flows — the
        # godot-shot package guard's id list was the only test naming
        # `shot flows`.
        stream = io.StringIO()
        code = cli.main(["shot", "flows", "--root", str(self.root)], stream=stream)
        out = stream.getvalue()
        self.assertEqual(code, 0, out)
        self.assertIn("pause: shots=1 asserts=1 covers=1", out)
        self.assertIn("RESULT PASS", out)
