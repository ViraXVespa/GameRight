"""The protocol surface's tree form (GR #2493, census stage
11): the source witness earns the surface, the declaration
names the tree's own templates, and the tree render produces
the renders from the tree's own code."""
import shutil
import tempfile
import unittest
from pathlib import Path

from gameright.core import protocolsrc
from gameright.core.cisetup import detect_surfaces
from gameright.core.mergeregen.surfaces import surface_generated

ROOT = Path(__file__).resolve().parents[3]


class WitnessTests(unittest.TestCase):
    def test_this_tree_carries_the_source(self):
        self.assertTrue(protocolsrc.carries_source(ROOT))
        self.assertEqual(
            protocolsrc.tree_template_names(ROOT),
            list(protocolsrc.PROTOCOL_DOCS),
        )

    def test_a_tree_without_the_source_carries_nothing(self):
        root = Path(tempfile.mkdtemp())
        self.assertFalse(protocolsrc.carries_source(root))
        self.assertEqual(protocolsrc.tree_template_names(root), [])
        ok, lines = protocolsrc.run_tree_protocol_sync(root)
        self.assertFalse(ok)
        self.assertIn("does not carry the protocol's source", lines[0])


class SurfaceTests(unittest.TestCase):
    def test_detection_earns_the_protocol_surface(self):
        surfaces, problems = detect_surfaces(ROOT)
        self.assertEqual(problems, [])
        self.assertIn("protocol", surfaces)

    def test_declaration_is_the_publish_set_over_the_templates(self):
        declared, problems = surface_generated(ROOT)
        self.assertEqual(problems, [])
        surface = declared["protocol"]
        self.assertEqual(surface.placement, "publish")
        self.assertEqual(
            surface.paths,
            tuple(
                f"protocol/{name}" for name in protocolsrc.PROTOCOL_DOCS
            ),
        )


class TreeRenderTests(unittest.TestCase):
    def test_the_tree_render_writes_the_renders_and_checks_clean(self):
        root = Path(tempfile.mkdtemp())
        shutil.copytree(
            ROOT / "packages",
            root / "packages",
            ignore=shutil.ignore_patterns(
                "build", "*.egg-info", "__pycache__"
            ),
        )
        (root / "design").mkdir()
        (root / "design" / "routes.yaml").write_text(
            "boot:\n  owner: the project owner\n", encoding="utf-8"
        )
        ok, lines = protocolsrc.run_tree_protocol_sync(root)
        self.assertTrue(ok, lines)
        for name in protocolsrc.PROTOCOL_DOCS:
            self.assertTrue((root / "protocol" / name).is_file(), name)
        self.assertEqual(protocolsrc.check_protocol_sync(root), [])
        shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
