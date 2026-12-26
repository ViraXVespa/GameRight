from starterkit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from gameright.core.mcp import command_writes
from gameright.core.registry import load_registry
from gameright.core.starter import build_starter, classify_tree
from starterkit import DOC_AVAILABLE, run_cli, snapshot


class SelfCreatedRootTests(unittest.TestCase):
    """Issue #567: the starter creates its own root. Root
    resolution demands a project marker, and the starter is
    the command that creates the markers — so run bare in an
    empty directory (the documented clean case) it takes the
    working directory itself as the root and says so on its
    face. The exception is the starter handler's alone: a
    marked ancestor still wins, and every other command
    still refuses no-root."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)

    @unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
    def test_bare_starter_in_an_empty_directory_creates_its_own_root(self):
        os.chdir(self.root)
        code, lines = run_cli(["setup", "starter"])
        self.assertEqual(code, 0, lines)
        self.assertTrue(
            any("creates its own root" in line for line in lines), lines
        )
        result = [line for line in lines if line.startswith("RESULT")][-1]
        self.assertTrue(result.startswith("RESULT PASS"), result)
        self.assertIn("root_source=working-directory", result)
        # The starter tree stands in the directory itself.
        for rel in ("AGENTS.md", "SETUP_NOTES.md", "documentation/design/routes.yaml"):
            self.assertTrue((self.root / rel).is_file(), rel)

    @unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
    def test_bare_starter_under_a_marked_ancestor_resolves_to_it(self):
        (self.root / ".git").mkdir()
        nested = self.root / "inner" / "deeper"
        nested.mkdir(parents=True)
        os.chdir(nested)
        code, lines = run_cli(["setup", "starter"])
        self.assertEqual(code, 0, lines)
        self.assertFalse(
            any("creates its own root" in line for line in lines), lines
        )
        result = [line for line in lines if line.startswith("RESULT")][-1]
        self.assertNotIn("root_source", result)
        # The lay-down anchored at the marked ancestor, not
        # in the directory the command was run from.
        self.assertTrue((self.root / "documentation" / "design" / "routes.yaml").is_file())
        self.assertFalse((nested / "design").exists())

    def test_another_command_bare_in_an_empty_directory_still_refuses(self):
        os.chdir(self.root)
        code, lines = run_cli(["doc", "changelog", "next"])
        self.assertEqual(code, 1, lines)
        self.assertIn("error=no-root", lines[-1])
        self.assertEqual(list(self.root.iterdir()), [])


class RefusalTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_unknown_module_refused(self):
        found = build_starter(self.root, modules=["bogus"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")
        self.assertTrue(any("graph" in line for line in found.lines))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unknown_route_refused(self):
        found = build_starter(self.root, routes=["sideways"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")
        text = "\n".join(found.lines)
        self.assertIn("sideways", text)
        self.assertIn("local, cloud, web", text)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unknown_agent_refused(self):
        found = build_starter(self.root, agents=["nobody"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")
        text = "\n".join(found.lines)
        self.assertIn("nobody", text)
        self.assertIn("grok-bot, grok-build, human-operator, opencode", text)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_parameterised_module_without_its_parameter_refused(self):
        for module in ("language", "machine", "tool-catalogues"):
            with self.subTest(module=module):
                found = build_starter(self.root, modules=[module])
                self.assertEqual(found.status, "FAIL")
                self.assertEqual(found.fields["error"], "bad-arguments")
                self.assertEqual(list(self.root.iterdir()), [])

    def test_bad_topic_refused(self):
        found = build_starter(self.root, topic="Not A Slug")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")

    def test_doc_toolset_missing_refused_before_writing(self):
        found = build_starter(self.root, available=set())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "doc-toolset-missing")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_missing_root_is_an_honest_info(self):
        found = build_starter(self.root / "gone")
        self.assertEqual(found.status, "INFO")


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        design = self.root / "design"
        protocol = self.root / "protocol"
        design.mkdir()
        protocol.mkdir()
        (design / "combat.md").write_text(
            "# Combat\n\nStatus: current plan\n", encoding="utf-8")
        (design / "build-tools.md").write_text(
            "# Build tools\n\nStatus: protocol\n", encoding="utf-8")
        (design / "refactor-plan.md").write_text(
            "# Refactor plan\n\nStatus: current plan\n", encoding="utf-8")
        (protocol / "old-law.md").write_text(
            "# Old law\n\nStatus: settled\n", encoding="utf-8")

    def test_worksheet_classifies_each_doc(self):
        found = classify_tree(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["docs"], 4)
        by_rel = {line.split(" | ")[0]: line for line in found.lines}
        self.assertIn("class: design", by_rel["design/combat.md"])
        self.assertIn("class: protocol", by_rel["design/build-tools.md"])
        self.assertIn("-> protocol/build-tools.md", by_rel["design/build-tools.md"])
        self.assertIn("class: hybrid", by_rel["design/refactor-plan.md"])
        self.assertIn("class: protocol", by_rel["protocol/old-law.md"])
        self.assertIn("nothing was moved", found.lines[-1])

    def test_worksheet_writes_nothing(self):
        before = snapshot(self.root)
        classify_tree(self.root)
        self.assertEqual(snapshot(self.root), before)

    def test_empty_tree_classifies_to_the_laydown_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = classify_tree(Path(tmp))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["docs"], 0)
        self.assertTrue(any("no corpus yet" in line for line in found.lines))


class RegistryTests(unittest.TestCase):

    def test_mcp_access_classification(self):
        command = next(
            c for c in load_registry().commands() if c.id == "setup starter"
        )
        self.assertTrue(command_writes(command, {}))
        self.assertFalse(command_writes(command, {"classify": True}))


if __name__ == "__main__":
    unittest.main()
