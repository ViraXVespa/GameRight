"""Tests for per-surface size enforcement (issue #1942): which
surface a run belongs to, what blocks there, and what the run
shows. A surface declared not to enforce is not shown the size
checks; every other check's failure still speaks in full there.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gameright.core.found import Found
from gameright.prove.diffprove import prove_diff
from gameright.prove.ruleset import gate_off, gate_off_by, measured_not_blocking
from gameright.prove.surfacegate import (
    current_surface,
    quiet_for_surface,
    surface_enforces,
    surface_quiet,
)

ROUTES = (
    "surface_config:\n"
    "  local:\n    size_enforcement: false\n"
    "  web:\n    size_enforcement: false\n"
    "  cloud:\n    size_enforcement: true\n"
    "  maintenance:\n    size_enforcement: true\n"
)
RULES = (
    "checks:\n"
    "  contracts:\n    enabled: false\n"
    "  catalogs:\n    enabled: false\n"
    "  load-graph:\n    always: true\n"
    "  docs-size:\n"
    "    always: true\n"
    "    tiers:\n"
    "      door:\n"
    "        limit: 10\n"
    '        when: ["README.md"]\n'
)
IDENTITY = {"judged_by": "gameright-prove", "judge_version": "1", "judge_via": "editable"}


class SurfaceCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "design").mkdir()
        (self.root / "design" / "routes.yaml").write_text(ROUTES, encoding="utf-8")

    def on(self, surface=None, head=None):
        env = {k: v for k, v in os.environ.items()
               if k not in ("GAMERIGHT_SURFACE", "GITHUB_HEAD_REF")}
        if surface:
            env["GAMERIGHT_SURFACE"] = surface
        if head:
            env["GITHUB_HEAD_REF"] = head
        return mock.patch.dict(os.environ, env, clear=True)


class SurfaceReadTests(SurfaceCase):
    def test_the_named_surface_and_the_branch_decide(self):
        for head, surface, enforces in (
            ("bot/size", "cloud", True),
            ("maintenance/pass", "maintenance", True),
            ("grok/ui", "local", False),
            ("slice/ui", "local", False),
            ("grok-build-w3", "local", False),
            ("desk/any", "default", False),
        ):
            with self.subTest(head=head), self.on(head=head):
                self.assertEqual(current_surface(self.root), surface)
                self.assertIs(surface_enforces(self.root), enforces)
        with self.on(surface="web", head="bot/size"):
            self.assertEqual(current_surface(self.root), "web")

    def test_an_undeclared_tree_keeps_its_tree_wide_gate(self):
        (self.root / "design" / "routes.yaml").write_text("code_roots: [src]\n", encoding="utf-8")
        (self.root / "design" / "prove_rules.yaml").write_text(
            "checks:\n  file-cap:\n    gate: off\n", encoding="utf-8")
        with self.on(surface="cloud"):
            self.assertIsNone(surface_enforces(self.root))
            self.assertTrue(gate_off(self.root, "file-cap"))
            self.assertFalse(gate_off(self.root, "docs-size"))

    def test_only_a_declared_surface_is_quiet(self):
        for surface, quiet in (("local", True), ("web", True), ("cloud", False), ("default", False)):
            with self.subTest(surface=surface), self.on(surface=surface):
                self.assertIs(surface_quiet(self.root), quiet)


class WrapNamingTests(SurfaceCase):
    """The stood-down verdict line names the declaration
    that stood the gate down (issues #1751, #1942): under
    surface_config the surface declaration is named, never
    a ruleset key that did not stand it down."""

    def _found(self):
        return Found(
            lines=["OVER\tsrc/big.py\t200 over the cap"],
            status="FAIL",
            fields={"over": 1},
        )

    def test_an_unenforcing_surface_is_named(self):
        with self.on(surface="local"):
            self.assertEqual(gate_off_by(self.root, "file-cap"), "surface")
            wrapped = measured_not_blocking(self._found(), "file-cap", self.root)
        self.assertEqual(wrapped.status, "PASS")
        self.assertIn(
            "surface_config declaration in design/routes.yaml",
            wrapped.lines[-1],
        )
        self.assertNotIn("prove ruleset declares", wrapped.lines[-1])

    def test_an_enforcing_surface_stands_no_gate_down(self):
        with self.on(surface="cloud"):
            self.assertIsNone(gate_off_by(self.root, "file-cap"))
            self.assertFalse(gate_off(self.root, "file-cap"))


class StandaloneTests(SurfaceCase):
    LINES = ["OVER\tsrc/big.py\t200 over the cap"]

    def test_a_quiet_surface_is_told_only_that_it_was_recorded(self):
        with self.on(surface="local"):
            status, lines, fields = quiet_for_surface(
                self.root, "FAIL", list(self.LINES), {"over": 1, **IDENTITY})
        self.assertEqual(status, "INFO")
        self.assertEqual(len(lines), 1)
        self.assertNotIn("cap", " ".join(lines))
        self.assertEqual(fields, IDENTITY)

    def test_an_instrument_that_could_not_judge_still_speaks(self):
        with self.on(surface="local"):
            read = quiet_for_surface(self.root, "FAIL", ["nothing was judged"], {"error": "no-root"})
        self.assertEqual(read, ("FAIL", ["nothing was judged"], {"error": "no-root"}))

    def test_an_enforcing_surface_sees_it_all(self):
        with self.on(surface="cloud"):
            read = quiet_for_surface(self.root, "FAIL", list(self.LINES), {"over": 1})
        self.assertEqual(read, ("FAIL", self.LINES, {"over": 1}))


class UmbrellaTests(SurfaceCase):
    """The umbrella over one oversized page and one standing
    failure whose own words speak of a gate, a cap and coverage:
    words are never the filter, the check's name is."""

    WORDS = ["the gate over this area lost its coverage: cap missing"]

    def setUp(self):
        super().setUp()
        (self.root / "design" / "prove_rules.yaml").write_text(RULES, encoding="utf-8")
        (self.root / "README.md").write_text("x" * 60 + "\n", encoding="utf-8")
        (self.root / "changed.py").write_text("a = 1\n", encoding="utf-8")
        for args in (("init", "-q"), ("add", "-A")):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def run_on(self, surface):
        failing = Found(lines=list(self.WORDS), status="FAIL", fields={})
        with self.on(surface=surface), mock.patch(
                "gameright.prove.diffproverun.stage3.load_graph", return_value=failing):
            return prove_diff(self.root, timeout=60)

    def test_an_enforcing_surface_is_blocked_by_the_page(self):
        found = self.run_on("cloud")
        self.assertTrue(any(line.startswith("check docs-size: FAIL") for line in found.lines), found.lines)
        self.assertNotIn("gate_off", found.fields)
        self.assertEqual(found.fields["failed"], 2, found.lines)

    def test_a_quiet_surface_is_not_shown_the_page_and_keeps_the_rest(self):
        found = self.run_on("local")
        self.assertFalse(any("docs-size" in line or "file-cap" in line for line in found.lines), found.lines)
        self.assertNotIn("gate_off", found.fields)
        self.assertEqual(found.fields["failed"], 1, found.lines)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("  " + self.WORDS[0], found.lines)

    def test_the_default_session_is_shown_and_not_blocked(self):
        found = self.run_on("default")
        self.assertEqual(found.fields["gate_off"], "docs-size")
        self.assertEqual(found.fields["failed"], 1, found.lines)


if __name__ == "__main__":
    unittest.main()
