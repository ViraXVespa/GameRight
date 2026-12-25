from __future__ import annotations
import shutil
import tempfile
from pathlib import Path
from .. import promo
from ..clip import H264, ClipError, _font, _run, aspect_box, info, join as _xfade_join, load_movies, trim, zoom


PLATE_W = 0.44  # lower-third plate width cap, share of the frame width


SUB_K = 0.045  # lower-third subline height as a share of the frame height


def strip_png(title: str, sub: str, w: int, h: int, font: str, path: Path, accent=(255, 206, 92, 255), sub_k: float = SUB_K, bottom_pad: int = 0) -> tuple[int, int]:
    """Lower-third strip, bottom-centre (clear of the top BEFORE/AFTER
    chips): a dark plate sized to the text, accent bar on its left, title
    and optional subline (sub_k x h). Returns its (y, height)."""
    Image, _, ImageDraw, _, _ = promo._pil()
    k = h / 720
    f1, f2 = promo._f(font, int(46 * k)), promo._f(font, max(10, int(sub_k * h)), "Medium")
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    t1 = d.textbbox((0, 0), title, font=f1)
    t2 = d.textbbox((0, 0), sub, font=f2) if sub else (0, 0, 0, 0)
    room = int(w * PLATE_W) - int(62 * k)  # the promo BEFORE/AFTER chips sit bottom-left/right: keep the plate between them
    while max(t1[2], t2[2]) > room and f1.size > 12:
        f1, f2 = promo._f(font, f1.size - 2), promo._f(font, max(10, f2.size - 1), "Medium")
        t1, t2 = d.textbbox((0, 0), title, font=f1), (d.textbbox((0, 0), sub, font=f2) if sub else (0, 0, 0, 0))
    pad = int(18 * k)
    bh = pad * 2 + (t1[3] - t1[1]) + ((t2[3] - t2[1]) + int(10 * k) if sub else 0)
    bw = min(w, max(t1[2], t2[2]) + int(64 * k) + pad)
    x, y = (w - bw) // 2, int(h * 0.95) - bh - bottom_pad
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + bw, y + bh], fill=(12, 12, 16, 200))
    d.rectangle([x + int(16 * k), y + pad, x + int(24 * k), y + bh - pad], fill=accent)
    d.text((x + int(44 * k), y + pad - t1[1]), title, font=f1, fill=(245, 245, 245, 255))
    if sub:
        d.text((x + int(44 * k), y + pad + (t1[3] - t1[1]) + int(10 * k) - t2[1]), sub, font=f2, fill=(200, 200, 205, 255))
    img.save(path)
    return y, bh


def lower_third(src: Path, title: str, out: Path, sub: str = "", start: float = 0.1, dur: float = 2.2, font: str = "",
                sub_k: float = SUB_K, bottom_pad: int = 0, src_info: dict | None = None) -> Path:
    i = src_info if src_info is not None else info(src)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        strip_png(title, sub, i["w"], i["h"], _font(font), T / "s.png", sub_k=sub_k, bottom_pad=bottom_pad)
        fc = ("[1:v]format=rgba,fade=t=in:st=%.3f:d=0.3:alpha=1,fade=t=out:st=%.3f:d=0.3:alpha=1[l];"
              "[0:v][l]overlay=0:0:shortest=1,format=yuv420p[o]") % (start, start + max(0.4, dur - 0.3))
        _run(["-i", str(src), "-loop", "1", "-framerate", "30", "-t", "%.3f" % i["sec"], "-i", str(T / "s.png"),
              "-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
    return out


JOINS = {"fade": ("fade", None), "cut": ("cut", 0.0), "dip": ("fadeblack", 0.5), "whip": ("slideleft", 0.25)}


def join(segs: list[Path], how: str, fade: float, out: Path, first_info: dict | None = None) -> Path:
    """Montage join: fade (crossfade by `fade`), cut (straight concat),
    dip (through black) or whip (fast slide). first_info: a caller that
    already probed segs[0] (the compose pipeline, issue #346) threads
    its result in instead of paying a second ffprobe for the same file."""
    tr, d = JOINS[how]
    if tr == "cut":
        first = first_info if first_info is not None else info(segs[0])
        norm = "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,fps=%s,format=yuv420p,setsar=1" % (
            first["w"], first["h"], first["w"], first["h"], first["fps"])
        n = len(segs)
        fc = ";".join("[%d:v]%s[v%d]" % (k, norm, k) for k in range(n)) + ";" + "".join("[v%d]" % k for k in range(n)) + "concat=n=%d:v=1:a=0[o]" % n
        _run([a for s in segs for a in ("-i", str(s))] + ["-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
        return out
    return _xfade_join(segs, d if d is not None else fade, out, tr, first_info=first_info)


def join_each(segs: list[Path], hows: list[str], fade: float, out: Path, first_info: dict | None = None) -> Path:
    """Join with one way per seam (hows[k] joins segs[k] to segs[k + 1]);
    one way for all -> join(). first_info threads a caller's existing
    probe of segs[0] into the first seam only (issue #346); later seams
    start from join outputs nobody has probed."""
    if len(set(hows)) <= 1:
        return join(segs, hows[0] if hows else "fade", fade, out, first_info=first_info)
    with tempfile.TemporaryDirectory() as td:
        acc = segs[0]
        for k, s in enumerate(segs[1:]):
            nxt = Path(td) / ("j%d.mp4" % k)
            join([acc, s], hows[k], fade, nxt, first_info=first_info if k == 0 else None)
            acc = nxt
        shutil.copy2(acc, out)
    return out
