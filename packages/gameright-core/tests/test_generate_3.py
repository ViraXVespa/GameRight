from generatekit import *  # noqa: F401,F403
import io
import json
import tempfile
import tomllib
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from gameright.core import __version__, generate
from gameright.core.registry import GROUP_NAMES, Registry, load_registry
from generatekit import REPO_ROOT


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
