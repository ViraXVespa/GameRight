from generatekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import __version__, generate
from gameright.core.registry import GROUP_NAMES, Registry, load_registry
from generatekit import requires_full_surface


class McpGenerationTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()
        self.tools = generate.mcp_tools(self.registry)
        self.by_name = {tool["name"]: tool for tool in self.tools}
        self.op_schemas = generate.mcp_op_schemas(self.registry)

    def test_one_root_per_group_plus_the_server_root(self):
        groups = []
        for group, _purpose in self.registry.groups():
            if self.registry.commands(group):
                groups.append(group)
        self.assertEqual(
            sorted(self.by_name),
            sorted([generate.root_name(g) for g in groups] + [generate.SERVER_ROOT]),
        )

    def test_root_descriptions_and_op_enums_come_from_the_definitions(self):
        purposes = dict(self.registry.groups())
        for group, _purpose in self.registry.groups():
            commands = self.registry.commands(group)
            if not commands:
                continue
            tool = self.by_name[generate.root_name(group)]
            self.assertTrue(tool["description"].startswith(purposes[group]))
            schema = tool["inputSchema"]
            self.assertEqual(schema["required"], ["op"])
            self.assertEqual(
                schema["properties"]["op"]["enum"],
                [command.name for command in commands],
            )
            for command in commands:
                self.assertIn(
                    f"- {command.name} — {command.help}", tool["description"]
                )

    def test_op_schemas_come_from_the_definition(self):
        for command in self.registry.commands():
            schema = self.op_schemas[generate.root_name(command.group)][command.name]
            self.assertEqual(schema["type"], "object")
            self.assertEqual(
                sorted(schema["properties"]),
                sorted(
                    generate.mcp_argument_key(command, arg)
                    for arg in command.args
                ),
            )

    @requires_full_surface
    def test_flag_argument_becomes_a_boolean_property(self):
        schema = self.op_schemas["gameright_look"]["about"]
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
        self.assertEqual(generate.mcp_op_schemas(load_registry()), self.op_schemas)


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


    def test_generation_is_deterministic(self):
        self.assertEqual(generate.catalog_md(load_registry()), self.catalog)


class WriteFormTests(unittest.TestCase):
    """Issue #946: the generated surfaces' write form is
    stated — every file write_all writes goes
    through write_text with newline="\\n", so the
    surfaces carry \\n endings on every platform rather
    than the platform text mode's translation."""

    def test_write_all_writes_with_the_stated_newline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seen: list[dict] = []
            real_write_text = Path.write_text

            def recording(self, data, *args, **kwargs):
                seen.append(kwargs)
                return real_write_text(self, data, *args, **kwargs)

            with mock.patch.object(Path, "write_text", recording):
                written = generate.write_all(root, load_registry())
            self.assertTrue(written)
            self.assertEqual(len(seen), len(written))
            for kwargs in seen:
                self.assertEqual(kwargs.get("newline"), "\n")
                self.assertEqual(kwargs.get("encoding"), "utf-8")


class CurrencyTests(unittest.TestCase):
    # The committed files' currency is no longer asserted here
    # (issue #732): the surfaces are regenerated at commit time
    # and verified by the verify-only read (issue #1307) —
    # generate.run_tree_generate's write + --check, driven by
    # the commit-time hook — so a change is never taxed here
    # for its committed copies' freshness. What stays asserted
    # in this class is the machinery that verification stands
    # on: stale detection, the stamp report, and the
    # generator's determinism.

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
