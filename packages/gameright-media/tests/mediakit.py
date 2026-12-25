from __future__ import annotations
import io
import json
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli, generate  # noqa: E402
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402






HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


try:
    import PIL  # noqa: F401

    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


SPEC = {
    "cues": [
        {"name": "p1_blip", "scale": 32000,
         "graph": ["mix", ["sine", 440, 0.05, 0.3, True, 1.0], ["noise", 0.04, 0.2, 0.0]]},
        {"name": "p1_thud", "scale": 16000,
         "graph": ["cat", ["sine", 220, 0.03, 0.25, True, 0.7], ["sine", 330, 0.02, 0.25, False, 1.0]]},
        {"name": "p2_chime", "scale": 32000, "graph": ["sine", 660, 0.04, 0.3, True, 1.0]},
    ]
}


def run_cli(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


def _static_clip(path: Path, size: str = "160x120", dur: float = 3.0,
                 extra: str = "") -> Path:
    vf = f"drawbox=x=96:y=66:w=40:h=30:color=0xff4040@1:t=fill{extra}"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-i", f"color=c=0x182028:size={size}:rate=10:duration={dur}",
         "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
         str(path)],
        check=True, capture_output=True, text=True,
    )
    return path


def _banded_clip(path: Path, dur: float = 1.5) -> Path:
    """A 240x180 clip in three vertical bands: red | green | blue."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for colour in ("0xff0000", "0x00c000", "0x0000ff"):
        cmd += ["-f", "lavfi", "-i", f"color=c={colour}:size=80x180:rate=10:duration={dur}"]
    cmd += ["-filter_complex", "[0][1][2]hstack=inputs=3", "-c:v", "libx264",
            "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return path


def _frame_pixel(clip: Path, t: float, xy: tuple[int, int], tmp: Path) -> tuple[int, int, int]:
    from PIL import Image

    png = tmp / "frame.png"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clip),
         "-ss", str(t), "-frames:v", "1", str(png)],
        check=True, capture_output=True, text=True,
    )
    with Image.open(png) as img:
        return img.convert("RGB").getpixel(xy)


def _lavfi_clip(path: Path, source: str, size: str = "160x120",
                rate: int = 10, duration: float = 2) -> None:
    # lavfi attaches a source's first option with '=' and the
    # rest with ':' — "color=c=red" already carries its first.
    sep = ":" if "=" in source else "="
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-i",
         f"{source}{sep}size={size}:rate={rate}:duration={duration}",
         "-c:v", "libx264", "-preset", "ultrafast",
         "-pix_fmt", "yuv420p", str(path)],
        check=True, capture_output=True, text=True)


def _concat_copy(paths: list[Path], out: Path) -> None:
    """A stream-copy join through the concat demuxer — the join
    shape that preserves each segment's frames bit for bit, and
    (when the segments differ) the parameter change."""
    listing = out.with_suffix(".txt")
    listing.write_text(
        "".join(f"file '{p}'\n" for p in paths), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "concat", "-safe", "0", "-i", str(listing),
         "-c", "copy", str(out)],
        check=True, capture_output=True, text=True)


def _mean_rgb(path: Path) -> tuple[float, float, float]:
    from PIL import Image

    with Image.open(path) as im:
        px = list(im.convert("RGB").get_flattened_data())
    n = len(px)
    return tuple(sum(p[i] for p in px) / n for i in range(3))


class ClipCommandCase(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        for name, src in (("a", "testsrc2"), ("b", "smptebars")):
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-f", "lavfi", "-i", f"{src}=size=160x120:rate=10:duration=1",
                 "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                 str(self.root / f"{name}.mp4")],
                check=True, capture_output=True, text=True,
            )
        self.a = self.root / "a.mp4"
        self.b = self.root / "b.mp4"

    def tearDown(self):
        self._td.cleanup()

    def clip(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "clip", *argv], self.logs)

    def out(self, name: str) -> Path:
        return self.root / name


class SfxCommandCase(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        spec_dir = self.root / "tools" / "data"
        spec_dir.mkdir(parents=True)
        (spec_dir / "sfx-cues.json").write_text(json.dumps(SPEC), encoding="utf-8")

    def tearDown(self):
        self._td.cleanup()

    def build(self, **kw):
        return sfx.build_sfx(self.root, **kw)

    def _write_spec(self, cues: list) -> None:
        (self.root / "tools" / "data" / "sfx-cues.json").write_text(
            json.dumps({"cues": cues}), encoding="utf-8"
        )


class ClipComposeCase(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.a = _static_clip(self.root / "a.mp4")          # bg + red block at 96,66,40x30
        self.plain = _static_clip(self.root / "plain.mp4", extra=":enable='eq(0,1)'")
        self.ba_a = _static_clip(self.root / "ba_a.mp4", size="320x240", dur=2.0,
                                 extra=":enable='eq(0,1)'")
        self.ba_b = _static_clip(self.root / "ba_b.mp4", size="320x240", dur=2.0)
        big = self.root / "ba_big.mp4"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
             "-i", "color=c=0x802020:size=320x240:rate=10:duration=2",
             "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(big)],
            check=True, capture_output=True, text=True)
        self.ba_big = big

    def tearDown(self):
        self._td.cleanup()

    def clip(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "clip", *argv], self.logs)

    def out(self, name: str) -> Path:
        return self.root / name

    def _native_spec(self, name: str = "sidecar.json") -> Path:
        spec = {"in": "a.mp4", "steps": [
            {"op": "export", "for": "portrait", "fill": "track", "size": "120x150"},
        ]}
        sp = self.root / name
        sp.write_text(json.dumps(spec), encoding="utf-8")
        return sp

    def _assert_sidecar_refused(self, sidecar_text: str, *needles: str):
        (self.root / "a.comparison.json").write_text(sidecar_text, encoding="utf-8")
        code, text = self.clip("spec", str(self._native_spec()),
                               "--out", str(self.out("sc.mp4")))
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", text)
        self.assertIn("comparison sidecar", text)
        self.assertIn("is not usable", text)
        for needle in needles:
            self.assertIn(needle, text)

    def _assert_spec_refused(self, spec_text: str, *needles: str):
        sp = self.root / "bad.json"
        sp.write_text(spec_text, encoding="utf-8")
        code, text = self.clip("spec", str(sp), "--out", str(self.out("bad.mp4")))
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", text)
        for needle in needles:
            self.assertIn(needle, text)
