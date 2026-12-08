"""Generation tests: both derived surfaces match the registry, always."""
import io
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, generate
from gameright.core.registry import GROUP_NAMES, Registry, load_registry

REPO_ROOT = Path(__file__).resolve().parents[3]


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job).

    A single-package install is a supported configuration with a
    smaller registry (the step-7 independence legs run each
    package's suite alone); tests that compare the registry against
    the committed full-surface generated files skip there and run
    in the full-install job.
    """
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


class McpGenerationTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()
        self.tools = generate.mcp_tools(self.registry)
        self.by_name = {tool["name"]: tool for tool in self.tools}

    def test_one_tool_per_command(self):
        commands = self.registry.commands()
        self.assertEqual(len(self.tools), len(commands))
        self.assertEqual(
            sorted(self.by_name),
            sorted(command.tool_name for command in commands),
        )

    def test_tool_descriptions_and_schemas_come_from_the_definition(self):
        for command in self.registry.commands():
            tool = self.by_name[command.tool_name]
            self.assertEqual(tool["description"], command.help)
            schema = tool["inputSchema"]
            self.assertEqual(schema["type"], "object")
            self.assertEqual(
                sorted(schema["properties"]),
                sorted(arg.name.replace("-", "_") for arg in command.args),
            )

    @requires_full_surface
    def test_flag_argument_becomes_a_boolean_property(self):
        schema = self.by_name["gameright_look_about"]["inputSchema"]
        self.assertEqual(
            schema["properties"]["verbose"],
            {
                "type": "boolean",
                "default": False,
                "description": "Also show each command's handler path.",
            },
        )

    def test_generation_is_deterministic(self):
        self.assertEqual(generate.mcp_tools(load_registry()), self.tools)


class CatalogGenerationTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()
        self.catalog = generate.catalog_md(self.registry)

    def test_every_group_and_command_appears(self):
        for group in GROUP_NAMES:
            self.assertIn(f"## {group} ", self.catalog)
        for command in self.registry.commands():
            self.assertIn(f"### `gameright {command.id}`", self.catalog)
            self.assertIn(command.help, self.catalog)

    @requires_full_surface
    def test_arguments_are_listed(self):
        self.assertIn("`--verbose` (flag)", self.catalog)

    def test_generation_is_deterministic(self):
        self.assertEqual(generate.catalog_md(load_registry()), self.catalog)


class CurrencyTests(unittest.TestCase):
    @requires_full_surface
    def test_committed_generated_files_are_current(self):
        self.assertEqual(generate.stale_files(REPO_ROOT, load_registry()), [])

    def test_check_detects_a_missing_or_stale_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                sorted(generate.stale_files(root, load_registry())),
                [generate.CATALOG_FILE, generate.MCP_FILE],
            )
            generate.write_all(root, load_registry())
            self.assertEqual(generate.stale_files(root, load_registry()), [])
            (root / "generated" / generate.CATALOG_FILE).write_text(
                "hand edit\n", encoding="utf-8"
            )
            self.assertEqual(
                generate.stale_files(root, load_registry()),
                [generate.CATALOG_FILE],
            )

    def test_registry_rejects_unknown_group_and_duplicates(self):
        from gameright.core.registry import Command

        registry = Registry()
        with self.assertRaises(ValueError):
            registry.register(
                Command("x", "dance", "help", "gameright.core.definitions:about")
            )
        registry.register(
            Command("about", "look", "help", "gameright.core.definitions:about")
        )
        with self.assertRaises(ValueError):
            registry.register(
                Command("about", "look", "again", "gameright.core.definitions:about")
            )


class NoCheckoutTests(unittest.TestCase):
    """Round-19 audit F6: from a pip-installed package there is no
    checkout above the module, and repo_root used to fall back to
    counting parents — landing in site-packages, where --check
    reported current files "stale" and write mode created a
    generated/ folder inside the venv. No markers now means a
    plain refusal; an explicit --root keeps working."""

    def _installed_file(self, root: Path) -> str:
        """A generate.py path in a fake site-packages layout."""
        return str(root / "site-packages" / "gameright" / "core" / "generate.py")

    def test_repo_root_is_none_outside_a_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = self._installed_file(Path(tmp))
            with mock.patch.object(generate, "__file__", fake):
                self.assertIsNone(generate.repo_root())

    def test_repo_root_finds_the_checkout(self):
        # Control: unpatched, the walk finds this very checkout.
        self.assertEqual(generate.repo_root(), REPO_ROOT)

    def test_main_refuses_without_a_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake = self._installed_file(Path(tmp))
            with mock.patch.object(generate, "__file__", fake):
                for argv in (["--check"], []):
                    stream = io.StringIO()
                    with redirect_stdout(stream):
                        code = generate.main(argv)
                    out = stream.getvalue()
                    self.assertEqual(code, 1)
                    self.assertIn("needs a GameRight checkout", out)
                    self.assertIn("RESULT FAIL", out)
                    self.assertIn("error=no-checkout", out)
            # Write mode wrote nothing into the fake site-packages.
            self.assertFalse((Path(tmp) / "site-packages" / "generated").exists())

    def test_main_with_explicit_root_still_works(self):
        # Control: --root names the root outright; a tree whose
        # generated files were just written checks PASS.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, load_registry())
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = generate.main(["--check", "--root", str(root)])
            self.assertEqual(code, 0)
            self.assertIn("generated surfaces are current", stream.getvalue())


class VersionTests(unittest.TestCase):
    def test_pyproject_version_matches_package_version(self):
        data = tomllib.loads(
            (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )
        self.assertEqual(data["project"]["version"], __version__)


if __name__ == "__main__":
    unittest.main()
