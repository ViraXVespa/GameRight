from shipkit import *  # noqa: F401,F403
from pathlib import Path
import fixtures  # noqa: E402
from gameright.godot.ship import (
    _version_label,
    build_mips,
    build_ship_check,
    parse_preset_details,
    parse_presets,
    publish_notes,
    run_export,
    run_export_content,
    run_export_itch,
    stamp_export,
)
from shipkit import TreeCase
from test_ship_postexport import declare_ship


TEXTURE_OFF = """[remap]
importer="texture"
type="CompressedTexture2D"

[params]
compress/mode=0
mipmaps/generate=false
"""


TEXTURE_NO_FLAG = """[remap]
importer="texture"

[params]
compress/mode=0

[deps]
source_file="res://assets/sprites/x.png"
"""


NON_TEXTURE = """[remap]
importer="scene"

[params]
mipmaps/generate=false
"""


class MipsTests(TreeCase):
    def _tree(self) -> Path:
        folder = self.root / "assets" / "sprites"
        folder.mkdir(parents=True)
        (folder / "off.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        (folder / "noflag.png.import").write_text(TEXTURE_NO_FLAG, encoding="utf-8")
        (folder / "scene.import").write_text(NON_TEXTURE, encoding="utf-8")
        ui = self.root / "assets" / "ui"
        ui.mkdir(parents=True)
        (ui / "ignored.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        return self.root

    def test_check_fails_then_write_passes(self):
        self._tree()
        found = build_mips(self.root, check_only=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["flipped"], 1)
        self.assertEqual(found.fields["inserted"], 1)
        # Check mode wrote nothing.
        self.assertIn(
            "mipmaps/generate=false",
            (self.root / "assets" / "sprites" / "off.png.import").read_text(),
        )
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.status, "PASS")
        off = (self.root / "assets" / "sprites" / "off.png.import").read_text()
        self.assertIn("mipmaps/generate=true", off)
        noflag = (self.root / "assets" / "sprites" / "noflag.png.import").read_text()
        # Inserted inside [params], before the [deps] section.
        self.assertLess(noflag.index("mipmaps/generate=true"), noflag.index("[deps]"))
        # UI imports are never touched.
        self.assertIn(
            "mipmaps/generate=false",
            (self.root / "assets" / "ui" / "ignored.png.import").read_text(),
        )
        found = build_mips(self.root, check_only=True)
        self.assertEqual(found.status, "PASS")

    def test_no_imports_is_info(self):
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.fields["found"], 0)

    def test_mips_dispatches_check_then_write(self):
        # Issue #310: the command itself, not only build_mips — the
        # guard's id list was the only test naming `ship mips`.
        self._tree()
        logs = Path(self._tmp.name) / "wdb-logs"
        code, out = fixtures.run_cli(
            ["ship", "mips", "--root", str(self.root), "--check"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("RESULT FAIL", out)
        code, out = fixtures.run_cli(["ship", "mips", "--root", str(self.root)], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn(
            "mipmaps/generate=true",
            (self.root / "assets" / "sprites" / "off.png.import").read_text(),
        )

    def test_undeclared_output_names_the_default_folders(self):
        self._tree()
        found = build_mips(self.root, check_only=True)
        self.assertTrue(
            any(
                "assets/sprites" in line and "the defaults" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_declared_mip_dirs_replace_the_defaults_wholesale(self):
        # A tree declaring its own folders: only those are flipped;
        # the default folders are not consulted at all.
        textures = self.root / "assets" / "textures"
        textures.mkdir(parents=True)
        (textures / "rock.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        sprites = self.root / "assets" / "sprites"
        sprites.mkdir(parents=True)
        (sprites / "hero.png.import").write_text(TEXTURE_OFF, encoding="utf-8")
        declare_ship(
            self.root, "ship:\n  mip_dirs: [assets/textures]\n"
        )
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["files"], 1)
        self.assertIn(
            "mipmaps/generate=true", (textures / "rock.png.import").read_text()
        )
        self.assertIn(
            "mipmaps/generate=false", (sprites / "hero.png.import").read_text()
        )
        self.assertTrue(
            any("declared as mip_dirs" in line for line in found.lines),
            found.lines,
        )

    def test_broken_ship_section_fails_mips_plainly(self):
        self._tree()
        declare_ship(self.root, "ship:\n  mip_dirs: assets/sprites\n")
        found = build_mips(self.root, check_only=False)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "ship-config")
