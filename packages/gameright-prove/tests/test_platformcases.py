"""The platform sweep: declared cases run, known failures follow their
issues, and moved test modules leave the suite runners (GR #2291)."""
from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from gameright.core import platformfact, suiterun, suiteshard
from gameright.core.platformtests import migrated_tests
from gameright.prove.platformcases import load_platform_cases, run_platform
from gameright.prove.platformcases.execute import Outcome
from gameright.prove.platformcases.run import settle_known

HERE = platformfact.detect_platform()
OTHER = next(p for p in platformfact.NAMED_PLATFORMS if p != HERE)
SCOPE = 'scope:\n  linux: "l"\n  windows: "w"\n  macos: "m"\ncases:\n'
MODULE = "import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertTrue({ok})\n"


class PlatformSweep(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "design").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "tests/test_moved.py").write_text(MODULE.format(ok=False))
        (self.root / "tests/test_kept.py").write_text(MODULE.format(ok=True))

    def declare(self, body: str):
        (self.root / "design/platform_cases.yaml").write_text(SCOPE + body)

    def test_moved_modules_run_only_in_the_sweep(self):
        self.declare('  moved:\n    covers: [a]\n    why: "w"\n    tests: [tests/test_moved.py]\n')
        suite = str(self.root / "tests")
        self.assertEqual(suiteshard.suite_modules(suite), ["test_kept"])
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GAMERIGHT_FAILURE", "GITHUB_STEP"))}
        self.assertEqual(suiterun.run_suite(suite, stream=io.StringIO(), environ=env), 0)
        out = self.root / "r.json"
        found = run_platform(self.root, out=str(out))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(json.loads(out.read_text())["cases"][0]["verdict"], "FAIL")

    def test_cases_for_other_platforms_and_missing_programs(self):
        self.declare(
            f'  away:\n    covers: [a]\n    why: "w"\n    run: "{{python}} -V"\n    platforms: [{OTHER}]\n'
            '  needs:\n    covers: [a]\n    why: "w"\n    run: "{python} -V"\n    needs: [no-such-program-2291]\n')
        found = run_platform(self.root)
        self.assertEqual((found.status, found.fields["unrunnable"]), ("FAIL", 1))
        self.assertIn("away", "\n".join(found.lines))

    def test_known_failures_follow_their_issue(self):
        ref = ("o/r#1",)
        self.assertEqual(settle_known(Outcome("c", "FAIL", "x"), ref, lambda r: "open").verdict, "KNOWN")
        self.assertEqual(settle_known(Outcome("c", "FAIL", "x"), ref, lambda r: "closed").verdict, "FAIL")
        self.assertEqual(settle_known(Outcome("c", "FAIL", "x"), ref, lambda r: None).verdict, "UNRUNNABLE")

    def test_malformed_declarations_are_refused(self):
        for body in ('  c:\n    covers: [a]\n    run: "{python} -V"\n',
                     '  c:\n    covers: [a]\n    why: "w"\n    tests: [tests/test_none.py]\n',
                     '  c:\n    covers: [a]\n    why: "w"\n    run: "{python} -V"\n    known: ["macos"]\n'):
            self.declare(body)
            self.assertTrue(load_platform_cases(self.root)[2], body)

    def test_this_trees_declaration_reads(self):
        tree = Path(__file__).resolve().parents[3]
        cases, _, problem = load_platform_cases(tree)
        self.assertEqual(problem, "")
        self.assertTrue(cases and migrated_tests(tree))
