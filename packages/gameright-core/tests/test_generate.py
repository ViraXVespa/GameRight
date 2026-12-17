"""Generation tests: both derived surfaces match the registry, always."""
import io
import json
import shutil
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
    package's suite alone); tests that read the registry against
    the full surface's groups skip there and run in the
    full-install job.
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

    @requires_full_surface
    def test_arguments_are_listed(self):
        self.assertIn("`--verbose` (flag)", self.catalog)

    def test_generation_is_deterministic(self):
        self.assertEqual(generate.catalog_md(load_registry()), self.catalog)


class WriteFormTests(unittest.TestCase):
    """Issue #946: the generated surfaces' write form is
    denominated — every file write_all writes goes
    through write_text with newline="\\n", so the
    surfaces carry \\n endings on every platform rather
    than the platform text mode's translation."""

    def test_write_all_writes_with_the_denominated_newline(self):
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
    # (issue #732): the surfaces are regenerated at landing and
    # verified on the landed tree — generate.run_tree_generate's
    # write + --check, driven by the auto-render and the watcher's
    # reconcile act — so a change is never taxed for its committed
    # copies' freshness. What stays asserted in this class is the
    # machinery that verification stands on: stale detection, the
    # stamp report, and the generator's determinism.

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


class TreeGenerateTests(unittest.TestCase):
    """run_tree_generate (issue #732): the landing regeneration
    renders the tree's registry with the tree's own code — a
    subprocess over a fixture source tree (this repo's real core
    sources, copied) whose committed surfaces start stale."""

    def _source_tree(self, root: Path) -> Path:
        shutil.copytree(
            REPO_ROOT / "packages" / "gameright-core" / "src",
            root / "packages" / "gameright-core" / "src",
        )
        (root / "deps.toml").write_text("", encoding="utf-8")
        (root / "generated").mkdir(parents=True)
        (root / "generated" / generate.CATALOG_FILE).write_text(
            "stale\n", encoding="utf-8"
        )
        (root / "generated" / generate.MCP_FILE).write_text(
            "stale\n", encoding="utf-8"
        )
        return root

    def test_regenerates_stale_surfaces_and_verifies_them_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._source_tree(Path(tmp))
            ok, lines = generate.run_tree_generate(root)
            self.assertTrue(ok, lines)
            # The surfaces now equal a fresh render of this
            # environment's registry — the same registry the
            # tree's code builds here — and carry its stamp.
            self.assertEqual(generate.stale_files(root, load_registry()), [])
            stamp = generate.file_stamp(
                generate.CATALOG_FILE,
                (root / "generated" / generate.CATALOG_FILE).read_text(
                    encoding="utf-8"
                ),
            )
            self.assertIsNotNone(stamp)
            self.assertEqual(
                stamp["registry_sha256"],
                generate.registry_fingerprint(load_registry()),
            )

    def test_a_second_run_is_a_no_op_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._source_tree(Path(tmp))
            ok, lines = generate.run_tree_generate(root)
            self.assertTrue(ok, lines)
            before = {
                name: (root / "generated" / name).read_bytes()
                for name in (generate.CATALOG_FILE, generate.MCP_FILE)
            }
            ok, lines = generate.run_tree_generate(root)
            self.assertTrue(ok, lines)
            after = {
                name: (root / "generated" / name).read_bytes()
                for name in (generate.CATALOG_FILE, generate.MCP_FILE)
            }
            self.assertEqual(before, after)

    def test_refuses_a_tree_without_the_registry_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "generated").mkdir()
            ok, lines = generate.run_tree_generate(root)
            self.assertFalse(ok)
            self.assertIn(
                "does not carry the registry's source", "\n".join(lines)
            )
            self.assertEqual(list((root / "generated").iterdir()), [])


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


class ProducerStampTests(unittest.TestCase):
    """R4: every generated surface carries its producer identity —
    the gameright version plus a fingerprint of the registry it was
    generated from — and --check verifies the stamp from the file
    itself, so a stale or partial-registry regen is caught by what
    the artefact says produced it."""

    def setUp(self):
        self.registry = load_registry()
        self.stamp = generate.producer_stamp(self.registry)

    def _truncated_registry(self) -> Registry:
        """The 2026-12-09 failure, simulated: a partial install's
        registry, missing the last few commands of the full one."""
        commands = self.registry.commands()
        drop = 6 if len(commands) >= 12 else 1
        registry = Registry()
        for command in commands[:-drop]:
            registry.register(command)
        return registry

    def test_stamp_names_version_count_and_fingerprint(self):
        self.assertEqual(self.stamp["gameright"], __version__)
        self.assertEqual(self.stamp["commands"], len(self.registry.commands()))
        self.assertRegex(self.stamp["registry_sha256"], r"^[0-9a-f]{64}$")

    def test_fingerprint_is_deterministic(self):
        self.assertEqual(
            generate.registry_fingerprint(load_registry()),
            self.stamp["registry_sha256"],
        )
        self.assertEqual(
            generate.render_all(load_registry()),
            generate.render_all(self.registry),
        )

    def test_both_surfaces_carry_the_stamp(self):
        rendered = generate.render_all(self.registry)
        self.assertEqual(
            generate.file_stamp(
                generate.CATALOG_FILE, rendered[generate.CATALOG_FILE]
            ),
            self.stamp,
        )
        document = json.loads(rendered[generate.MCP_FILE])
        self.assertEqual(document["producer"], self.stamp)
        # The document's tools are the generator's own rendering.
        self.assertEqual(document["tools"], generate.mcp_tools(self.registry))
        self.assertEqual(
            generate.file_stamp(generate.MCP_FILE, rendered[generate.MCP_FILE]),
            self.stamp,
        )

    def test_check_fails_on_a_truncated_regen_naming_both_fingerprints(self):
        truncated = self._truncated_registry()
        truncated_stamp = generate.producer_stamp(truncated)
        # The truncated stamp differs — the premise named below.
        self.assertNotEqual(
            truncated_stamp["registry_sha256"], self.stamp["registry_sha256"]
        )
        self.assertLess(truncated_stamp["commands"], self.stamp["commands"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Surfaces written by the partial install, checked by the full one.
            generate.write_all(root, truncated)
            report = generate._stamp_report(root, self.registry)
            self.assertEqual(len(report), 2)
            for _name, line in report:
                self.assertIn("different registry", line)
                self.assertIn(truncated_stamp["registry_sha256"], line)
                self.assertIn(self.stamp["registry_sha256"], line)
            # And the other way: full surfaces, partial checker.
            generate.write_all(root, self.registry)
            report = generate._stamp_report(root, truncated)
            self.assertEqual(len(report), 2)
            for _name, line in report:
                self.assertIn("different registry", line)
                self.assertIn(self.stamp["registry_sha256"], line)
                self.assertIn(truncated_stamp["registry_sha256"], line)

    def test_unstamped_files_fail_check_as_unstamped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, self.registry)
            self.assertEqual(generate._stamp_report(root, self.registry), [])
            # Strip the stamps back to the pre-stamp shapes.
            catalog = (root / "generated" / generate.CATALOG_FILE).read_text(
                encoding="utf-8"
            )
            lines = [
                line for line in catalog.splitlines()
                if not line.startswith("Producer: ")
            ]
            (root / "generated" / generate.CATALOG_FILE).write_text(
                "\n".join(lines) + "\n", encoding="utf-8"
            )
            (root / "generated" / generate.MCP_FILE).write_text(
                json.dumps(generate.mcp_tools(self.registry), indent=2) + "\n",
                encoding="utf-8",
            )
            for name in (generate.CATALOG_FILE, generate.MCP_FILE):
                text = (root / "generated" / name).read_text(encoding="utf-8")
                self.assertIsNone(generate.file_stamp(name, text))
            report = generate._stamp_report(root, self.registry)
            self.assertEqual(len(report), 2)
            for _name, line in report:
                self.assertIn("unstamped", line)
                self.assertIn("carries no producer stamp", line)

    def test_regeneration_is_byte_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, self.registry)
            first = {
                name: (root / "generated" / name).read_bytes()
                for name in generate.render_all(self.registry)
            }
            generate.write_all(root, load_registry())
            second = {
                name: (root / "generated" / name).read_bytes()
                for name in generate.render_all(self.registry)
            }
            self.assertEqual(first, second)
            self.assertEqual(generate._stamp_report(root, self.registry), [])

    def test_main_check_reports_the_truncated_case(self):
        truncated = self._truncated_registry()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, truncated)
            stream = io.StringIO()
            with redirect_stdout(stream):
                code = generate.main(["--check", "--root", str(root)])
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL", out)
            self.assertIn(
                generate.producer_stamp(truncated)["registry_sha256"], out
            )
            self.assertIn(self.stamp["registry_sha256"], out)
            generate.write_all(root, self.registry)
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
