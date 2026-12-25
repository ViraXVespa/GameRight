from statusorientkit import *  # noqa: F401,F403
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, mcp, statusorient
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusorient import build_bundle, bundle_lines
from statusorientkit import CHANGELOG, NOW, entry, full_files, make_tree, write_files


class AnchoredChangelogSectionTests(unittest.TestCase):
    """Issue #783: the bundle's derived label reads the chain
    the way ``next`` and the change check read it — anchored
    to the discovered base ref's pool — so the label it tells
    an arriving agent to name an entry against cannot disagree
    with the stated form ``next`` prints on the same tree.
    A remote with no discoverable base makes the section
    unreadable rather than served from the partial pool."""

    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True
        )

    def _commit(self, root: Path, message: str) -> None:
        self._git(root, "add", "-A")
        self._git(
            root, "-c", "user.email=test@example.com", "-c",
            "user.name=Test", "commit", "-qm", message,
        )

    def _stale_tree(self, tmp: tempfile.TemporaryDirectory) -> Path:
        """A sequential tree checked out stale: its own pool
        ends at 0.3.0 while the chain at origin/main stands at
        0.17.3 over the 0.17.0 line."""
        root = Path(tmp.name)
        write_files(root, {
            "CHANGELOG.md": "# Changelog\n\n## 0.2.0 — 2026-11-01\n",
            **dict([entry("0.2.1", "old"), entry("0.3.0", "older")]),
        })
        self._git(root, "init", "-q")
        self._commit(root, "the stale checkout point")
        for rel in ("0.2.1-old.md", "0.3.0-older.md"):
            (root / "changelog" / "unreleased" / rel).unlink()
        write_files(root, {
            "CHANGELOG.md": "# Changelog\n\n## 0.17.0 — 2026-12-01\n",
            **dict([
                entry("0.17.1", "one"), entry("0.17.2", "two"),
                entry("0.17.3", "three"),
            ]),
        })
        self._commit(root, "the base chain stands at 0.17.3")
        self._git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        self._git(
            root, "symbolic-ref", "refs/remotes/origin/HEAD",
            "refs/remotes/origin/main",
        )
        self._git(root, "checkout", "-q", "HEAD~1")
        return root

    def test_the_derived_label_reads_the_base_pool(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = self._stale_tree(tmp)
        bundle = build_bundle(root, moment=NOW)
        changelog = bundle["changelog"]
        self.assertEqual(changelog["state"], "read")
        self.assertEqual(changelog["current"], "0.17.0")
        self.assertEqual(
            changelog["current_source"], "CHANGELOG.md at origin/main"
        )
        self.assertEqual(changelog["base_ref"], "origin/main")
        self.assertEqual(changelog["chain_head"], "0.17.3")
        self.assertEqual(changelog["derived"], "0.17.3")
        # The pending list stays this tree's own pool.
        self.assertEqual(changelog["pending_count"], 2)
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("the current line is 0.17.0", text)
        self.assertIn("the pool derives 0.17.3", text)
        self.assertIn("scope: derived from the pool at origin/main", text)

    def test_a_remote_without_a_base_is_unreadable(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(root, {
            "CHANGELOG.md": CHANGELOG,
            "changelog/mode": "mode: pooled\n",
            **dict([entry("0.3.3", "alpha")]),
        })
        self._git(root, "init", "-q")
        self._commit(root, "fixture")
        self._git(
            root, "remote", "add", "origin",
            "https://example.invalid/witness.git",
        )
        bundle = build_bundle(root, moment=NOW)
        changelog = bundle["changelog"]
        self.assertEqual(changelog["state"], "unreadable")
        self.assertTrue(
            any("no base ref could be discovered" in p
                for p in changelog["problems"]),
            changelog["problems"],
        )
        text = "\n".join(bundle_lines(bundle))
        self.assertIn("no base ref could be discovered", text)
        self.assertNotIn("name the next entry", text)


class HandlerTests(unittest.TestCase):
    def call(self, root: Path, **overrides):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "orient")
        values = {
            "root": str(root),
            "requester": "",
            "config": "",
            "json": False,
        }
        values.update(overrides)
        args = SimpleNamespace(**values)
        out = Reporter(io.StringIO())
        ctx = Context(command, args, out, registry)
        status, fields = statusorient.orient(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_the_full_tree_passes_with_its_facts_as_fields(self):
        tmp, root = make_tree(full_files())
        self.addCleanup(tmp.cleanup)
        status, fields, text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "served")
        self.assertEqual(fields["version"], "0.3.2")
        self.assertEqual(fields["derived"], "0.3.3")
        self.assertEqual(fields["landing_checks"], 2)
        self.assertEqual(fields["prove_checks"], 4)
        self.assertIn("orientation bundle for", text)

    def test_a_bare_tree_refuses_in_plain_words(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        status, fields, text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-orientation-sources")
        self.assertIn("orientation refused", text)
        self.assertIn("empty universe", text)

    def test_a_defective_tree_fails_with_the_error_named(self):
        files = full_files()
        files["design/landing.yaml"] = "checks:\n  a:\n    fix: y\n"
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        status, fields, _text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "declared-source-unreadable")

    def test_the_json_form_is_the_bundle_itself(self):
        tmp, root = make_tree(full_files())
        self.addCleanup(tmp.cleanup)
        status, _fields, text = self.call(root, json=True)
        self.assertEqual(status, "PASS")
        bundle = json.loads(text)
        self.assertEqual(bundle["state"], "served")
        self.assertEqual(bundle["changelog"]["derived"], "0.3.3")
        self.assertEqual(bundle["landing"]["count"], 2)

    def test_config_names_the_declaration_directly(self):
        files = full_files()
        files["elsewhere.yaml"] = files.pop("design/landing.yaml")
        tmp, root = make_tree(files)
        self.addCleanup(tmp.cleanup)
        status, fields, _text = self.call(
            root, config=str(root / "elsewhere.yaml")
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["landing_checks"], 2)


class RegistryTests(unittest.TestCase):
    def test_the_command_is_registered_with_its_args(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "orient")
        self.assertEqual(
            [arg.name for arg in command.args],
            ["root", "requester", "config", "path", "surface", "json"],
        )

    def test_access_classifies_the_bundle_as_a_read(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "orient")
        self.assertEqual(mcp.ACCESS["status orient"], "read")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
