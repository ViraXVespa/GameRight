"""The worktree cut over a renderless protocol tree (GR
#2493): a declared protocol render missing in a tree that
carries the protocol source is materialized from the tree's
own templates by the cut's derivation; a genuinely missing
file still refuses."""
import shutil
import tempfile
import unittest
from pathlib import Path

from gameright.signal.worktreepool.cuts import CutRefusal, cut_set

ROOT = Path(__file__).resolve().parents[3]


def _fixture() -> Path:
    root = Path(tempfile.mkdtemp())
    shutil.copytree(
        ROOT / "packages",
        root / "packages",
        ignore=shutil.ignore_patterns("build", "*.egg-info", "__pycache__"),
    )
    (root / "design").mkdir()
    (root / "protocol").mkdir()
    return root


class CutProtocolRenderTests(unittest.TestCase):
    def test_the_cut_materializes_the_render(self):
        root = _fixture()
        (root / "design" / "routes.yaml").write_text(
            "worktree_roles:\n  build:\n"
            "    units: []\n"
            "    files: [protocol/worker.md, design/routes.yaml]\n",
            encoding="utf-8",
        )
        self.assertFalse((root / "protocol" / "worker.md").is_file())
        files = cut_set(root, "build")
        self.assertEqual(files, ["protocol/worker.md", "design/routes.yaml"])
        self.assertTrue((root / "protocol" / "worker.md").is_file())
        shutil.rmtree(root)

    def test_a_missing_authored_file_still_refuses(self):
        root = _fixture()
        (root / "design" / "routes.yaml").write_text(
            "worktree_roles:\n  build:\n"
            "    units: []\n"
            "    files: [protocol/worker.md, design/nope.md]\n",
            encoding="utf-8",
        )
        with self.assertRaises(CutRefusal):
            cut_set(root, "build")
        shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
