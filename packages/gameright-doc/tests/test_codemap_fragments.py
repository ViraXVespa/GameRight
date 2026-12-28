"""The code-map readers over a fragment tree (GR #2493): check,
row, patch and sync read the composed rows; patch writes the
touched system's fragment alone."""
import tempfile
import unittest
from pathlib import Path

from gameright.doc.codemap import build_check, build_patch, build_row
from gameright.doc.codemapsync import build_sync

HEAD = """# Code map — the authored rows

Status: index
Read when: the specimen

| System | Live files |
| --- | --- |
"""


def _tree() -> Path:
    root = Path(tempfile.mkdtemp())
    (root / "design").mkdir()
    (root / "scripts").mkdir()
    (root / "scripts" / "a.gd").write_text("# a\n", encoding="utf-8")
    (root / "design" / "code-map-rows.md").write_text(HEAD, encoding="utf-8")
    frag = root / "design" / "code-map-rows.d"
    frag.mkdir()
    (frag / "adapters.md").write_text(
        "| adapters — the specimen system | `scripts/a.gd` |\n",
        encoding="utf-8",
    )
    return root


class FragmentReaderTests(unittest.TestCase):
    def test_check_reads_the_composition(self):
        found = build_check(_tree())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["rows"], 1)

    def test_row_reads_the_composition(self):
        found = build_row(_tree(), "adapters")
        self.assertEqual(found.status, "PASS")

    def test_patch_writes_only_the_fragment(self):
        root = _tree()
        (root / "scripts" / "b.gd").write_text("# b\n", encoding="utf-8")
        head_before = (root / "design" / "code-map-rows.md").read_text(
            encoding="utf-8"
        )
        found = build_patch(
            root,
            system="adapters",
            adds=["scripts/b.gd"],
            removes=[],
            renames=[],
            dry_run=False,
        )
        self.assertEqual(found.status, "PASS")
        frag_text = (
            root / "design" / "code-map-rows.d" / "adapters.md"
        ).read_text(encoding="utf-8")
        self.assertIn("`b.gd`", frag_text)
        self.assertEqual(
            (root / "design" / "code-map-rows.md").read_text(encoding="utf-8"),
            head_before,
        )

    def test_sync_composes_and_writes_the_render(self):
        root = _tree()
        (root / "scripts" / "b.gd").write_text("# b\n", encoding="utf-8")
        found = build_sync(root)
        self.assertEqual(found.status, "PASS")
        render = (root / "design" / "code-map.md").read_text(encoding="utf-8")
        self.assertIn("`b.gd`", render)
        frag_text = (
            root / "design" / "code-map-rows.d" / "adapters.md"
        ).read_text(encoding="utf-8")
        self.assertNotIn("`b.gd`", frag_text)

    def test_refused_composition_fails_the_check(self):
        root = _tree()
        (root / "design" / "code-map-rows.md").write_text(
            HEAD + "| ghost — x | `scripts/a.gd` |\n", encoding="utf-8"
        )
        found = build_check(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "rows-refused")


if __name__ == "__main__":
    unittest.main()
