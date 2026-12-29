from generatekit import *  # noqa: F401,F403
import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
from gameright.core import __version__, generate
from gameright.core.generate import render as _generate_render
from gameright.core.registry import GROUP_NAMES, Registry, load_registry
from generatekit import REPO_ROOT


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
            names = generate.render_all(load_registry())
            before = {
                name: (root / "generated" / name).read_bytes()
                for name in names
            }
            ok, lines = generate.run_tree_generate(root)
            self.assertTrue(ok, lines)
            after = {
                name: (root / "generated" / name).read_bytes()
                for name in names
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
        """A generate package facade path in a fake site-packages layout."""
        return str(root / "site-packages" / "gameright" / "core" / "generate" / "__init__.py")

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

    def test_check_pass_counts_the_surfaces_without_rendering_twice(self):
        # The check's verdict stands on the stamp report's render;
        # the PASS report's files count names the surface set
        # (REGISTRY_FILES). A second full render paid only for
        # its length would show here as a second catalog build —
        # the one build every render pays.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate.write_all(root, load_registry())
            builds = []
            real_build = _generate_render.catalog_md

            def counting(registry, stamp=None):
                builds.append(1)
                return real_build(registry, stamp)

            with mock.patch.object(_generate_render, "catalog_md", counting):
                stream = io.StringIO()
                with redirect_stdout(stream):
                    code = generate.main(["--check", "--root", str(root)])
            out = stream.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("generated surfaces are current", out)
            self.assertIn(f"files={len(generate.REGISTRY_FILES)}", out)
            self.assertEqual(len(builds), 1)
