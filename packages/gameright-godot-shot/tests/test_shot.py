"""Shot group tests: the PNG codec, the pure builders, capture plumbing."""
import io
import json
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.godot_shot import pngimg
from gameright.godot_shot.flows import (
    bake_stamp,
    build_bake_check,
    build_flows,
    build_gaps,
)
from gameright.godot_shot.images import build_crop, build_diff, build_inspect
from gameright.godot_shot.protocol import (
    ShotConfig,
    assess_run,
    capture_argv,
    png_band,
    scan_output,
)


def chunk(kind, payload):
    """One PNG chunk with its CRC — the one shared copy (F-007); the
    codec tests used to redefine this identical writer per test."""
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(
        ">I", zlib.crc32(kind + payload) & 0xFFFFFFFF
    )


def solid(width, height, color):
    return pngimg.Image(width, height, bytes(color) * (width * height))


def two_tone(width=8, height=8):
    px = bytearray()
    for y in range(height):
        for x in range(width):
            px.extend((200, 30, 30, 255) if x < width // 2 else (30, 30, 200, 255))
    return pngimg.Image(width, height, bytes(px))


def filtered_png(width, height, rows_rgba, ftype):
    """Encode with a chosen row filter, to exercise the decoder's unfilter."""
    stride = width * 4
    raw = bytearray()
    prev = bytes(stride)
    for y in range(height):
        row = rows_rgba[y * stride : (y + 1) * stride]
        raw.append(ftype)
        if ftype == 0:
            raw.extend(row)
        elif ftype == 1:
            for i, b in enumerate(row):
                left = row[i - 4] if i >= 4 else 0
                raw.append((b - left) & 0xFF)
        elif ftype == 2:
            for i, b in enumerate(row):
                raw.append((b - prev[i]) & 0xFF)
        elif ftype == 3:
            for i, b in enumerate(row):
                left = row[i - 4] if i >= 4 else 0
                raw.append((b - ((left + prev[i]) >> 1)) & 0xFF)
        elif ftype == 4:
            for i, b in enumerate(row):
                a = row[i - 4] if i >= 4 else 0
                b_ = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                p = a + b_ - c
                pa, pb, pc = abs(p - a), abs(p - b_), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b_ if pb <= pc else c)
                raw.append((b - pred) & 0xFF)
        prev = bytes(row)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)

    return (
        pngimg.SIGNATURE
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )


class PngCodecTests(unittest.TestCase):
    def test_round_trip_rgba(self):
        img = two_tone(7, 5)
        back = pngimg.decode(pngimg.encode(img))
        self.assertEqual(back.size, (7, 5))
        self.assertEqual(back.pixels, img.pixels)

    def test_each_filter_decodes(self):
        img = two_tone(9, 6)
        for ftype in (0, 1, 2, 3, 4):
            back = pngimg.decode(filtered_png(9, 6, img.pixels, ftype))
            self.assertEqual(back.pixels, img.pixels, f"filter {ftype}")

    def test_gray_rgb_palette_and_alpha_expand(self):
        def make(ctype, rows, depth=8, extra=b""):
            ihdr = struct.pack(">IIBBBBB", 2, 1, depth, ctype, 0, 0, 0)

            return (
                pngimg.SIGNATURE
                + chunk(b"IHDR", ihdr)
                + extra
                + chunk(b"IDAT", zlib.compress(rows))
                + chunk(b"IEND", b"")
            )

        gray = pngimg.decode(make(0, b"\x00\x10\x80"))
        self.assertEqual(gray.pixel(1, 0), (128, 128, 128, 255))
        rgb = pngimg.decode(make(2, b"\x00\x01\x02\x03\x04\x05\x06"))
        self.assertEqual(rgb.pixel(0, 0), (1, 2, 3, 255))
        ga = pngimg.decode(make(4, b"\x00\x40\xff\x80\x00"))
        self.assertEqual(ga.pixel(0, 0), (64, 64, 64, 255))
        self.assertEqual(ga.pixel(1, 0), (128, 128, 128, 0))

        pal = pngimg.decode(
            make(3, b"\x00\x00\x01", extra=chunk(b"PLTE", bytes((255, 0, 0, 0, 255, 0))))
        )
        self.assertEqual(pal.pixel(0, 0), (255, 0, 0, 255))
        self.assertEqual(pal.pixel(1, 0), (0, 255, 0, 255))

    def test_16bit_keeps_high_byte(self):
        ihdr = struct.pack(">IIBBBBB", 1, 1, 16, 2, 0, 0, 0)

        data = (
            pngimg.SIGNATURE
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(b"\x00" + bytes((0x12, 0xFF, 0x80, 0x00, 0x00, 0x99))))
            + chunk(b"IEND", b"")
        )
        self.assertEqual(pngimg.decode(data).pixel(0, 0), (0x12, 0x80, 0x00, 255))

    def test_bad_bytes_raise_plain_error(self):
        with self.assertRaises(pngimg.PngError):
            pngimg.decode(b"not a png at all")
        with self.assertRaises(pngimg.PngError):
            pngimg.png_size(Path("/nonexistent/x.png"))


class DiffTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _pair(self, a_img, b_img):
        a, b = self.dir / "a.png", self.dir / "b.png"
        pngimg.write(a, a_img)
        pngimg.write(b, b_img)
        return a, b

    def test_identical_is_pass(self):
        a, b = self._pair(two_tone(), two_tone())
        found = build_diff(a, b)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["same"], 1)

    def test_changed_within_no_limit_is_info_and_writes_heatmap(self):
        mod = bytearray(two_tone().pixels)
        mod[0] = 0  # one pixel's red channel
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        out = self.dir / "diffs"
        found = build_diff(a, b, out_dir=out)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["changed"], 1)
        heat = pngimg.read(out / "b.diff.png")
        self.assertEqual(heat.pixel(0, 0), (255, 0, 0, 255))

    def test_over_max_ratio_fails_and_tol_forgives(self):
        mod = bytearray(two_tone().pixels)
        for i in range(0, len(mod), 4):
            mod[i] = 90
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        self.assertEqual(build_diff(a, b, max_ratio=0.5).status, "FAIL")
        self.assertEqual(build_diff(a, b, tol=200).status, "PASS")

    def test_negative_tol_refuses_instead_of_inverting(self):
        a, b = self._pair(two_tone(), two_tone())
        found = build_diff(a, b, tol=-1)
        # Round-13 audit F3: the refusal is FAIL (exit 1), matching
        # img compare — it used to return the default INFO status.
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("--tol must be 0 or more", "\n".join(found.lines))

    def test_negative_max_ratio_refuses_instead_of_passing(self):
        # Before: the handler silently dropped a negative limit to
        # "no limit", so identical frames PASSed under a gate the
        # user believed was set.
        a, b = self._pair(two_tone(), two_tone())
        found = build_diff(a, b, max_ratio=-0.5)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("--max-ratio must be 0 or more", "\n".join(found.lines))

    def test_mask_ignores_its_rectangle(self):
        mod = bytearray(two_tone().pixels)
        mod[0] = 0
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        # The changed pixel is at 0,0 of an 8x8 frame; a mask in
        # 1920x1080 reference px covering the whole frame hides it.
        found = build_diff(a, b, masks=[(0, 0, 1920, 1080)])
        self.assertEqual(found.status, "PASS")

    def test_size_mismatch_fails_and_dirs_pair_by_name(self):
        a, b = self._pair(two_tone(8, 8), two_tone(4, 4))
        self.assertEqual(build_diff(a, b).status, "FAIL")
        da, db = self.dir / "da", self.dir / "db"
        pngimg.write(da / "x.png", two_tone())
        pngimg.write(db / "x.png", two_tone())
        pngimg.write(db / "y.png", two_tone())
        found = build_diff(da, db)
        self.assertEqual(found.status, "FAIL")  # y.png only on one side
        self.assertEqual(found.fields["bad"], 1)

    def test_missing_path_is_fail(self):
        # Round-15 audit F1: this used to pin INFO — a missing named
        # input is a refusal (FAIL), matching `shot show` and the
        # img group; a driver could not tell "input missing" from
        # success by exit code.
        found = build_diff(self.dir / "nope.png", self.dir / "also-nope.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        # One side missing is the same refusal.
        a, _b = self._pair(two_tone(), two_tone())
        found = build_diff(a, self.dir / "nope.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)

    def test_file_against_folder_is_fail(self):
        # Round-15 audit F1: one file and one folder cannot pair up;
        # that refusal is FAIL too, not INFO.
        a, _b = self._pair(two_tone(), two_tone())
        found = build_diff(a, self.dir)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)

    def test_identical_non_png_is_unreadable_not_same(self):
        bad = self.dir / "bad.png"
        bad.write_bytes(b"this is not a png\n")
        found = build_diff(bad, bad)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["bad"], 1)
        self.assertEqual(found.fields["same"], 0)
        self.assertIn("unreadable", found.lines[1])

    def test_identical_corrupt_frame_in_both_dirs_fails(self):
        da, db = self.dir / "da", self.dir / "db"
        for d in (da, db):
            d.mkdir()
            (d / "x.png").write_bytes(b"corrupt in both runs")
        found = build_diff(da, db)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["bad"], 1)

    def test_unreadable_side_is_the_one_named(self):
        a = self.dir / "a.png"
        a.write_bytes(b"not a png")
        b = self.dir / "b.png"
        pngimg.write(b, two_tone())
        found = build_diff(a, b)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("a.png: not a PNG file", found.lines[1])

    def test_heatmap_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1: the diff heatmap's destination parent
        # ran through an existing file, so the PNG writer's mkdir
        # died as a raw FileExistsError traceback with no RESULT.
        blocker = self.dir / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        mod = bytearray(two_tone().pixels)
        mod[0] = 0
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        found = build_diff(a, b, out_dir=blocker / "diffs")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("cannot write", "\n".join(found.lines))
        self.assertNotIn("Traceback", "\n".join(found.lines))


class CropTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.png = self.dir / "shot.png"
        pngimg.write(self.png, two_tone(8, 8))

    def tearDown(self):
        self._tmp.cleanup()

    def test_crop_and_zoom(self):
        out = self.dir / "c.png"
        found = build_crop(self.png, "0,0,4,4", zoom=2, out=out)
        self.assertEqual(found.status, "PASS")
        img = pngimg.read(out)
        self.assertEqual(img.size, (8, 8))
        self.assertEqual(img.pixel(7, 7), (200, 30, 30, 255))

    def test_box_clamps_and_bad_box_is_fail(self):
        # Round-13 audit F3: a garbage --box is an argument refusal,
        # and argument refusals are FAIL across the shot group
        # (matching img compare) — the old INFO verdict exited 0.
        # A box that parses but does not overlap stayed INFO then:
        # the input file is fine, there is just nothing to crop.
        # Round-15 audit F1: a missing image no longer stays INFO —
        # a missing named input is a refusal (FAIL).
        # Round-16 audit F1: the non-overlap box no longer stays
        # INFO either — it produces no output because the request
        # cannot be satisfied, so it is a refusal (FAIL) like the
        # rest; the round-13 leave is overruled.
        found = build_crop(self.png, "6,6,10,10", zoom=1, out=self.dir / "c.png")
        self.assertEqual(found.status, "PASS")
        self.assertIn("clamped", "\n".join(found.lines))
        self.assertEqual(build_crop(self.png, "banana").status, "FAIL")
        self.assertEqual(build_crop(self.png, "100,100,4,4").status, "FAIL")
        self.assertEqual(build_crop(self.dir / "nope.png", "0,0,2,2").status, "FAIL")

    def test_unreadable_image_is_fail(self):
        # Round-15 audit F1: a corrupt named input refuses as FAIL,
        # like the missing one.
        bad = self.dir / "bad.png"
        bad.write_bytes(b"this is not a png\n")
        found = build_crop(bad, "0,0,2,2")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("is not readable", "\n".join(found.lines))

    def test_out_folder_refused_not_traceback(self):
        # Round-11 audit F2: --out naming a folder died inside the
        # PNG writer as a raw IsADirectoryError, no RESULT line.
        # Round-16 audit F1: the refusal's verdict is FAIL now, not
        # INFO — the rounds-11-15 deliberate leave is overruled.
        found = build_crop(self.png, "0,0,4,4", zoom=2, out=self.dir)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "output-is-folder")
        self.assertIn("Output is a folder, not a PNG file", "\n".join(found.lines))
        # Control: a file path still crops.
        out = self.dir / "ok.png"
        self.assertEqual(build_crop(self.png, "0,0,4,4", zoom=2, out=out).status, "PASS")
        self.assertTrue(out.is_file())

    def test_out_non_png_extension_refused(self):
        # Round-16 audit F2: --out crop.jpg (or no extension at
        # all) was silently filled with PNG bytes under a PASS,
        # contradicting the name the user pointed at — the
        # commands' own folder refusal states the .png contract.
        # Refused up front as FAIL, nothing written; the img
        # group's output-extension refusal is the model.
        for name in ("c.jpg", "noext"):
            target = self.dir / name
            found = build_crop(self.png, "0,0,4,4", zoom=2, out=target)
            self.assertEqual(found.status, "FAIL", name)
            self.assertEqual(found.fields["found"], 0)
            self.assertEqual(found.fields["error"], "output-extension")
            self.assertIn("not .png", "\n".join(found.lines))
            self.assertFalse(target.exists(), name)
        # Control: an upper-case .PNG is still a PNG name.
        out = self.dir / "c.PNG"
        self.assertEqual(build_crop(self.png, "0,0,4,4", zoom=2, out=out).status, "PASS")
        self.assertTrue(out.is_file())

    def test_png_write_through_a_file_raises_plain_words(self):
        # Round-12 audit F1, the shared writer: a destination whose
        # parent cannot be created raises PngError naming the path
        # and the OS reason, not a raw OSError.
        blocker = self.dir / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        with self.assertRaises(pngimg.PngError) as caught:
            pngimg.write(blocker / "out.png", two_tone())
        self.assertIn("cannot write", str(caught.exception))
        self.assertIn(str(blocker / "out.png"), str(caught.exception))

    def test_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1: --out under an existing file passed the
        # folder check and died in the writer's mkdir.
        # Round-16 audit F1: the write refusal's verdict is FAIL
        # now, not INFO — the deliberate leave is overruled.
        blocker = self.dir / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        found = build_crop(self.png, "0,0,4,4", zoom=2, out=blocker / "c.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("cannot write", "\n".join(found.lines))
        self.assertNotIn("Traceback", "\n".join(found.lines))
        # Control: a creatable missing parent still crops.
        out = self.dir / "new" / "c.png"
        self.assertEqual(build_crop(self.png, "0,0,4,4", zoom=2, out=out).status, "PASS")
        self.assertTrue(out.is_file())

    def test_zoom_zero_refused_by_the_builder(self):
        # Round-12 audit F4 (builder half): zoom 0 is outside the
        # stated 1-16 range and must refuse, like 100 does — the
        # handler half (an explicit --zoom 0 reaching the builder
        # instead of being defaulted to 2) is covered in test_shot2.
        # Round-13 audit F3: the refusal is FAIL, not INFO.
        found = build_crop(self.png, "0,0,4,4", zoom=0, out=self.dir / "c.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("--zoom 0 is outside 1-16", "\n".join(found.lines))
        self.assertFalse((self.dir / "c.png").exists())


class InspectTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_describe_two_tone(self):
        png = self.dir / "t.png"
        pngimg.write(png, two_tone(16, 16))
        found = build_inspect(png)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["blank"], 0)
        body = "\n".join(found.lines)
        # Content = pixels differing from the top-left (background) pixel,
        # so the box is the blue half, not the whole frame.
        self.assertIn("content-box=[8, 0, 8, 16]", body)
        self.assertIn("contrast:", body)

    def test_blank_fails(self):
        png = self.dir / "blank.png"
        pngimg.write(png, solid(16, 16, (10, 10, 10, 255)))
        found = build_inspect(png)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["blank"], 1)
        # Asking only for describe does not fail on blankness.
        self.assertEqual(build_inspect(png, "describe").status, "PASS")

    def test_missing_is_fail(self):
        # Round-15 audit F1: this used to pin INFO — a missing named
        # input is a refusal (FAIL), matching `shot show` and the
        # img group.
        found = build_inspect(self.dir / "nope.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)

    def test_directory_and_truncated_are_fail(self):
        # Round-15 audit F1: a directory where a file is required,
        # and a truncated (unreadable) PNG, refuse the same way.
        self.assertEqual(build_inspect(self.dir).status, "FAIL")
        trunc = self.dir / "trunc.png"
        trunc.write_bytes(b"\x89PNG\r\n\x1a\nshort")
        found = build_inspect(trunc)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("is not readable", "\n".join(found.lines))


def make_game_tree(root: Path) -> Path:
    (root / "tools/data/shot-flows").mkdir(parents=True)
    (root / "scripts/ui").mkdir(parents=True)
    (root / "scripts/ui/progress_ui.gd").write_text(
        'func open():\n\tmode = "shop"\n\tmode = "gear"\n', encoding="utf-8"
    )
    (root / "tools/data/shot-flows/states.json").write_text(
        json.dumps(
            {
                "sources": [
                    {"glob": "scripts/ui/**/*.gd", "regex": 'mode\\s*=\\s*"(\\w+)"', "prefix": "ui:"}
                ],
                "ignore": {},
            }
        ),
        encoding="utf-8",
    )
    (root / "tools/data/shot-flows/pause.json").write_text(
        json.dumps(
            {
                "name": "pause",
                "about": "pause pages",
                "covers": ["ui:shop"],
                "steps": [
                    {"op": "assert", "target": "host.ui.mode", "equals": "shop"},
                    {"op": "shot", "name": "shop"},
                ],
            }
        ),
        encoding="utf-8",
    )
    return root


class GapsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_game_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_gap_is_info_and_strict_fails(self):
        found = build_gaps(self.root)  # ui:gear has no flow
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["gaps"], 1)
        self.assertEqual(build_gaps(self.root, strict=True).status, "FAIL")

    def test_flow_problems_fail(self):
        (self.root / "tools/data/shot-flows/broken.json").write_text(
            json.dumps({"name": "broken", "covers": ["ui:nope"], "steps": []}),
            encoding="utf-8",
        )
        found = build_gaps(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 3)  # no shot, no assert, bad cover

    def test_no_states_file_is_info(self):
        empty = Path(self._tmp.name) / "elsewhere"
        empty.mkdir()
        self.assertEqual(build_gaps(empty).status, "INFO")

    def _gaps_with_sources(self, sources):
        (self.root / "tools/data/shot-flows/states.json").write_text(
            json.dumps({"sources": sources, "ignore": {}}), encoding="utf-8"
        )
        return build_gaps(self.root)

    def test_source_missing_glob_is_a_problem_not_a_traceback(self):
        found = self._gaps_with_sources([{"regex": 'mode\\s*=\\s*"(\\w+)"'}])
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 1)
        self.assertIn('"glob" is None', "\n".join(found.lines))

    def test_source_missing_regex_is_a_problem_not_a_traceback(self):
        found = self._gaps_with_sources([{"glob": "scripts/ui/**/*.gd"}])
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 1)
        self.assertIn('"regex" is None', "\n".join(found.lines))

    def test_source_uncompilable_regex_fails_instead_of_vanishing(self):
        # Before: the source was silently dropped and the verdict was
        # a green PASS over zero states.
        found = self._gaps_with_sources(
            [{"glob": "scripts/ui/**/*.gd", "regex": "[bad("}])
        self.assertEqual(found.status, "FAIL")
        self.assertGreaterEqual(found.fields["problems"], 1)
        self.assertIn("does not compile", "\n".join(found.lines))

    def test_source_wrong_typed_glob_is_a_problem(self):
        found = self._gaps_with_sources(
            [{"glob": 5, "regex": 'mode\\s*=\\s*"(\\w+)"'}])
        self.assertEqual(found.status, "FAIL")
        self.assertIn('"glob" is 5', "\n".join(found.lines))

    def test_source_regex_without_a_group_is_a_problem(self):
        found = self._gaps_with_sources(
            [{"glob": "scripts/ui/**/*.gd", "regex": "mode"}])
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no capture group", "\n".join(found.lines))

    def test_flows_survey(self):
        found = build_flows(self.root)
        self.assertEqual(found.fields["flows"], 1)
        self.assertIn("pause: shots=1 asserts=1 covers=1", "\n".join(found.lines))

    def test_flows_dispatches_through_the_cli(self):
        # Issue #310: the command itself, not only build_flows — the
        # godot-shot package guard's id list was the only test naming
        # `shot flows`.
        stream = io.StringIO()
        code = cli.main(["shot", "flows", "--root", str(self.root)], stream=stream)
        out = stream.getvalue()
        self.assertEqual(code, 0, out)
        self.assertIn("pause: shots=1 asserts=1 covers=1", out)
        self.assertIn("RESULT PASS", out)


HUB_PAIR = {
    "png": "assets/baked/hub_light.png",
    "source": "scripts/graphics/light_rt/hub_bake.gd",
    "stamp": "HUB_BAKE_STAMP",
}

GROUND_PAIR = {
    "png": "assets/baked/ground_wear.png",
    "source": "scripts/graphics/ground_shader.gd",
    "stamp": "GROUND_WEAR_STAMP",
}


class BakeCheckTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.img = two_tone(32, 32)
        self._write_pair(HUB_PAIR, self.img)
        self._declare([HUB_PAIR])

    def tearDown(self):
        self._tmp.cleanup()

    def _declare(self, pairs):
        path = self.root / "tools/data/bakes.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pairs": pairs}), encoding="utf-8")

    def _write_pair(self, pair, img, stamp=None):
        png_path = self.root / pair["png"]
        pngimg.write(png_path, img)
        src = self.root / pair["source"]
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(
            f'const {pair["stamp"]} := "{stamp or bake_stamp(img)}"\n',
            encoding="utf-8")

    def test_matching_stamp_passes(self):
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 1)

    def test_stale_stamp_fails(self):
        src = self.root / "scripts/graphics/light_rt/hub_bake.gd"
        src.write_text('const HUB_BAKE_STAMP := "0123456789abcdef"\n', encoding="utf-8")
        self.assertEqual(build_bake_check(self.root).status, "FAIL")

    def test_missing_png_fails_and_empty_tree_is_info(self):
        (self.root / "assets/baked/hub_light.png").unlink()
        self.assertEqual(build_bake_check(self.root).status, "FAIL")
        empty = Path(self._tmp.name) / "bare"
        empty.mkdir()
        found = build_bake_check(empty)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)
        # The INFO names the declaration to make, not the demo's pairs.
        self.assertIn("tools/data/bakes.json", "\n".join(found.lines))

    def test_non_demo_pair_passes(self):
        pair = {
            "png": "assets/baked/roof_light.png",
            "source": "scripts/lighting/roof_bake.gd",
            "stamp": "ROOF_BAKE_STAMP",
        }
        self._write_pair(pair, self.img)
        self._declare([pair])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 1)
        self.assertIn("ok   assets/baked/roof_light.png", "\n".join(found.lines))

    def test_demo_declaration_checks_both_pairs(self):
        # The demo's own declaration (its two pairs, as documented)
        # reproduces the old hardcoded behaviour: the matching pair
        # passes, the stale one fails, both are counted.
        self._write_pair(GROUND_PAIR, self.img, stamp="0123456789abcdef")
        self._declare([HUB_PAIR, GROUND_PAIR])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 2)
        text = "\n".join(found.lines)
        self.assertIn("ok   assets/baked/hub_light.png", text)
        self.assertIn("FAIL assets/baked/ground_wear.png stamp", text)

    def test_declared_pair_with_no_files_fails(self):
        # A declared pair is an assertion: both files gone is a
        # stale declaration, not a pair to skip.
        self._declare([HUB_PAIR, GROUND_PAIR])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 2)
        self.assertIn("neither", "\n".join(found.lines))

    def test_malformed_declaration_fails(self):
        path = self.root / "tools/data/bakes.json"
        path.write_bytes(b"\xff\xfe\x00\x01")
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 1)
        self.assertIn("is not readable JSON", "\n".join(found.lines))
        path.write_text(json.dumps({"pairz": []}), encoding="utf-8")
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn('has no "pairs"', "\n".join(found.lines))
        path.write_text(
            json.dumps({"pairs": [{"png": "a.png", "source": "a.gd"}]}),
            encoding="utf-8")
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn('"stamp" is None', "\n".join(found.lines))

    def test_empty_pairs_declaration_passes(self):
        self._declare([])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 0)
        self.assertEqual(found.fields["found"], 1)
        self.assertIn("declares no bake pairs", "\n".join(found.lines))


class CapturePlumbingTests(unittest.TestCase):
    def test_argv_carries_the_protocol(self):
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="hub", seed=7, floor=2),
        )
        self.assertEqual(argv[0], "/opt/godot")
        self.assertIn("--path", argv)
        self.assertIn("--gameright-shot", argv)
        self.assertIn("--gameright-shot-scene=hub", argv)  # the name passes through verbatim
        self.assertIn("--gameright-shot-seed=7", argv)
        self.assertIn("--gameright-shot-aim=0", argv)  # aim line off unless asked

    def test_scene_flag_override_wins_and_names_pass_through(self):
        # A scenes.json entry's "flag" is the protocol flag verbatim;
        # without one, the scene name itself reaches the driver
        # unchanged — no name is mapped to another, not even to
        # "dungeon" (the retired table's fallback).
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="lobby", scene_flag="menu"),
        )
        self.assertIn("--gameright-shot-scene=menu", argv)
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="arena"),
        )
        self.assertIn("--gameright-shot-scene=arena", argv)
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="dungeon"),
        )
        self.assertIn("--gameright-shot-scene=dungeon", argv)

    def test_argv_show_defaults_hidden_and_passes_1_verbatim(self):
        # --gameright-shot-show= carries cfg.show (#231): hidden
        # unless a run asks to present the game — the request a
        # movie run needs when the host hides the game in an
        # uncontained viewport and the movie maker records the
        # root viewport instead.
        argv = capture_argv(
            "godot", Path("/game"), Path("/out/p.png"), ShotConfig(scene="hub"))
        self.assertIn("--gameright-shot-show=0", argv)
        argv = capture_argv(
            "godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="hub", show=1))
        self.assertIn("--gameright-shot-show=1", argv)
        self.assertNotIn("--gameright-shot-show=0", argv)

    def test_no_pixels_goes_headless(self):
        argv = capture_argv(
            "godot", Path("/game"), Path("/out/p.png"), ShotConfig(no_pixels=True)
        )
        self.assertIn("--headless", argv)
        self.assertIn("--gameright-shot-nopix=1", argv)

    def test_needs_import(self):
        from gameright.godot_shot.driver import _needs_import

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.assertTrue(_needs_import(root))
            (root / ".godot" / "imported").mkdir(parents=True)
            self.assertFalse(_needs_import(root))

    def test_band_and_scan(self):
        self.assertEqual(png_band(0, 0, 0), "fail")
        self.assertEqual(png_band(100, 10, 10), "warn")
        self.assertEqual(png_band(5000, 10, 10), "good")
        shots, errors = scan_output("SHOT: ok\nSCRIPT ERROR: boom\nnoise\n")
        self.assertEqual(len(shots), 1)
        self.assertEqual(len(errors), 1)

    def test_assess_run_verdicts(self):
        with tempfile.TemporaryDirectory() as td:
            png = Path(td) / "p.png"
            # Deterministic noise, so the PNG stays over the warn band.
            import random

            px = bytearray(random.Random(7).randbytes(64 * 64 * 4))
            for i in range(3, len(px), 4):
                px[i] = 255
            pngimg.write(png, pngimg.Image(64, 64, bytes(px)))
            ok = assess_run(root=Path(td), out_png=png, returncode=0, output="SHOT: done\n")
            self.assertEqual(ok.status, "PASS")
            self.assertEqual(ok.fields["band"], "good")
            bad = assess_run(
                root=Path(td), out_png=png, returncode=0, output="SCRIPT ERROR: x\n"
            )
            self.assertEqual(bad.status, "FAIL")
            gone = assess_run(
                root=Path(td), out_png=Path(td) / "nope.png", returncode=0, output=""
            )
            self.assertEqual(gone.status, "FAIL")
            slow = assess_run(
                root=Path(td), out_png=png, returncode=None, output="", timed_out=True
            )
            self.assertEqual(slow.status, "FAIL")


class FlowRefusalTests(unittest.TestCase):
    """Round-14 audit F3: shot flow's refusals (flow not found,
    unreadable JSON, bad header/steps) came back RESULT INFO with
    exit 0, where every sibling shot refusal is FAIL + exit 1 — a
    driver could not tell "the flow ran" from "the flow never ran"
    by exit code. The refusals happen before Godot launches, so
    these tests pass the test interpreter itself as the --godot
    binary: preflight accepts the file and the binary never runs.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "project.godot").write_text(
            '[application]\nconfig/name="Fixture"\n', encoding="utf-8")
        self.flows = self.root / "tools" / "data" / "shot-flows"
        self.flows.mkdir(parents=True)

    def run_flow(self, name):
        stream = io.StringIO()
        code = cli.main(
            ["shot", "flow", name, "--root", str(self.root),
             "--godot", sys.executable, "--no-pixels"],
            stream=stream,
        )
        return code, stream.getvalue()

    def test_flow_not_found_fails(self):
        code, text = self.run_flow("nosuchflow")
        self.assertEqual(code, 1, text)
        self.assertIn("Shot flow not found: nosuchflow.", text)
        self.assertIn("RESULT FAIL", text)

    def test_unreadable_flow_fails(self):
        (self.flows / "bad.json").write_text("{bad json", encoding="utf-8")
        code, text = self.run_flow("bad")
        self.assertEqual(code, 1, text)
        self.assertIn("is not readable JSON.", text)
        self.assertIn("RESULT FAIL", text)

    def test_empty_steps_flow_fails(self):
        (self.flows / "empty.json").write_text('{"steps": []}', encoding="utf-8")
        code, text = self.run_flow("empty")
        self.assertEqual(code, 1, text)
        self.assertIn("Bad flow in empty.json", text)
        self.assertIn("RESULT FAIL", text)

    def test_non_list_steps_flow_fails(self):
        (self.flows / "strsteps.json").write_text(
            '{"steps": "notalist"}', encoding="utf-8")
        code, text = self.run_flow("strsteps")
        self.assertEqual(code, 1, text)
        self.assertIn("Bad flow in strsteps.json", text)
        self.assertIn("RESULT FAIL", text)

    def test_valid_flow_is_not_refused_at_load(self):
        # Control: a well-formed flow gets past every load refusal
        # and reaches the run (the header line prints). The run
        # itself then fails — the "binary" is the test interpreter,
        # not Godot — but that verdict comes from the run, not from
        # a refusal, and no refusal text appears.
        (self.flows / "ok.json").write_text(
            json.dumps({"steps": [{"op": "shot", "name": "gate"}]}),
            encoding="utf-8")
        code, text = self.run_flow("ok")
        self.assertIn("# shot flow: ok", text)
        self.assertNotIn("Bad flow", text)
        self.assertNotIn("not readable JSON", text)
        self.assertNotIn("RESULT INFO", text)


class CliDispatchTests(unittest.TestCase):
    def test_shot_commands_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            png = Path(td) / "t.png"
            pngimg.write(png, two_tone(8, 8))
            stream = io.StringIO()
            code = cli.main(["shot", "inspect", str(png)], stream=stream)
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", stream.getvalue())
            stream = io.StringIO()
            code = cli.main(["shot", "bake-check", "--root", td], stream=stream)
            self.assertEqual(code, 0)
            self.assertIn("RESULT INFO", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
