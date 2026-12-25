from __future__ import annotations
import json
import shutil
import tempfile
from pathlib import Path
from .. import promo
from ..clip import H264, ClipError, _font, _run, aspect_box, info, join as _xfade_join, load_movies, trim, zoom


def portrait_geometry(region, w: int, h: int, size=(720, 1280)):
    """Shared source crop and native-canvas content rectangle for
    portrait/map boxes."""
    W, H = size
    ph = min(H, W * 9 // 8) // 2 * 2
    aspect = W / ph
    x, y, cw, ch = aspect_box(region, aspect, w, h, pad=0.125, min_w=h * 0.6 * aspect)
    cw, ch = max(2, int(cw) // 2 * 2), max(2, int(ch) // 2 * 2)
    return (int(min(x, w - cw)), int(min(y, h - ch)), cw, ch), (0, (H - ph) // 2, W, ph)


def portrait_box(box, geometry):
    """Map source-pixel callout geometry after the portrait crop (not
    burned-in chips)."""
    (x, y, cw, ch), (dx, dy, dw, dh) = geometry
    return [(box[0] - x) * dw / cw + dx, (box[1] - y) * dh / ch + dy, box[2] * dw / cw, box[3] * dh / ch]


def load_comparison_sidecar(sidecar: Path) -> dict:
    """Load a producer's .comparison.json sidecar, refusing in plain
    words when it is not readable JSON or not an object naming
    "before" and "after" — the shape every comparison recipe needs.
    The one guarded load, shared by the montage compose site and
    reframe() so a bad sidecar refuses the same way from either door.
    """
    try:
        comparison = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise ClipError(f"comparison sidecar {sidecar} is not usable: not readable JSON") from None
    if not isinstance(comparison, dict) or "before" not in comparison or "after" not in comparison:
        raise ClipError(f"comparison sidecar {sidecar} is not usable: "
                        "it must be an object naming \"before\" and \"after\"")
    return comparison


def reframe(src: Path, region, out: Path, size, comparison=None, base=Path("."), identity=True) -> bool:
    """Rebuild a known comparison from clean legs, crop both, THEN draw
    native identity chips.

    Explicit spec recipes or the producer's sidecar are required; opaque
    legacy video cannot reveal hidden source pixels or reliable
    comparison timing. Missing legs fail.
    """
    sidecar = src.with_suffix(".comparison.json")
    if comparison is None:
        if not sidecar.is_file():
            return False
        comparison = load_comparison_sidecar(sidecar)
        base = sidecar.parent
    d = dict(comparison)
    expected = d.pop("source_sha256", None)
    if expected and promo._digest(src) != expected:
        raise ClipError("comparison recipe is stale for baked source: " + str(src))
    clean_hashes = d.pop("clean_sha256", None)
    before, after = [Path(d.pop(key)) for key in ("before", "after")]
    legs = [p if p.is_absolute() else base / p for p in (before, after)]
    for leg in legs:
        if not leg.is_file():
            raise ClipError("comparison clean source missing: " + str(leg))
    if clean_hashes and [promo._digest(leg) for leg in legs] != clean_hashes:
        raise ClipError("comparison clean sources changed since baking")
    zoom_spec, zoom_in = d.pop("zoom", None), d.pop("zoom_in", 0.8)
    start, end = d.pop("trim", (0, None))
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        for k, leg in enumerate(legs):
            if zoom_spec:
                i = info(leg)
                leg = zoom(leg, (0, 0, i["w"], i["h"]), zoom_spec, T / ("z%d.mp4" % k), (i["w"], i["h"]), 0, zoom_in)
            legs[k] = portrait(leg, region, T / ("p%d.mp4" % k), size=size, comparison=False)
        promo.wipe(legs[0], legs[1], T / "native.mp4", record=False, identity=identity, **d)
        if start or end is not None:
            trim(T / "native.mp4", start, end if end is not None else info(T / "native.mp4")["sec"], out)
        else:
            shutil.copy2(T / "native.mp4", out)
    return True


def portrait(src: Path, region, out: Path, title: str = "", sub: str = "", font: str = "", size=(720, 1280), comparison=None, base=Path("."), defer_identity=False) -> Path:
    """Crop source pixels to the native canvas before any chips; optional
    band text.

    size is preserved (including 4:5); geometry is shared with
    portrait_box. Known comparisons rebuild clean A/B legs and redraw
    identity after cropping.
    """
    Image, _, ImageDraw, _, _ = promo._pil()
    if comparison is not False and reframe(src, region, out, size, comparison, base, identity=not defer_identity):
        return out
    i = info(src)
    W, H = size
    (cx, cy, cw, ch), (_, top, _, ph) = portrait_geometry(region, i["w"], i["h"], size)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        f1, f2 = promo._f(_font(font), int(0.06 * H)), promo._f(_font(font), int(0.032 * H), "Medium")
        for txt, f, band_y in ((title, f1, top // 2), (sub, f2, top + ph + (H - top - ph) // 2)):
            if txt:
                b = d.textbbox((0, 0), txt, font=f)
                while b[2] - b[0] > W * 0.92 and f.size > 12:
                    f = promo._f(_font(font), f.size - 4)
                    b = d.textbbox((0, 0), txt, font=f)
                d.text(((W - (b[2] - b[0])) // 2 - b[0], band_y - (b[3] - b[1]) // 2 - b[1]), txt, font=f, fill=(245, 245, 245, 255))
        img.save(T / "bands.png")
        fc = ("[0:v]crop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos,setsar=1,pad=%d:%d:0:%d:color=0x0c0c10[v];"
              "[v][1:v]overlay=0:0:shortest=1,format=yuv420p[o]") % (int(cw) // 2 * 2, int(ch) // 2 * 2, int(cx), int(cy), W, ph, W, H, top)
        _run(["-i", str(src), "-loop", "1", "-framerate", "30", "-t", "%.3f" % i["sec"], "-i", str(T / "bands.png"),
              "-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
    return out
