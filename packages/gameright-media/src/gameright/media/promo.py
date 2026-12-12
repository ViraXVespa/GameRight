"""Promo styling for ``gameright media clip`` — ported from the demo's
clip_promo.py.

The promo before/after wipe (used by ``clip wipe|ba --style promo``):
one dominant label chip (big word + small subline) bottom-left that
crossfades BEFORE -> AFTER while the divider crosses the middle, a
smootherstep sweep with a glowing divider and round grip, then an
optional end card (last frame blurred and darkened, title + subline
fading up). Overlays are drawn once with Pillow and slid or faded by
ffmpeg. Also here: the chip/card drawing the compose layer shares,
the comparison recipe sidecar a baked promo wipe leaves behind, and
the deferred native identity chips (``identities``) the portrait
comparison rebuild draws last.

Like the demo, the drawing needs Pillow; without it these functions
raise ClipError in plain words (the same shape as ``clip mark``).
"""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

from .clip import H264, ClipError, _font, _run, ffmpeg_version, info

INK = (20, 18, 24, 215)
COL = ((200, 200, 205, 255), (255, 206, 92, 255))
GOLD = (255, 214, 120, 255)


def _pil():
    try:
        from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont
    except ImportError:
        raise ClipError("promo styling needs Pillow (the PIL package) to draw its overlays") from None
    return Image, ImageColor, ImageDraw, ImageFilter, ImageFont


def resize_rgba(im, size):
    """Scale an RGBA image the way the demo's imglib.geom.resize_rgba
    does for the compose layer's chip guard: nearest when both sides
    grow, otherwise one premultiplied box (area) average.

    Deliberately a twin, not an import: gameright-media installs
    with gameright-core and Pillow only, so it cannot reach
    imglib.geom. Named divergence: the shrink path is Pillow's
    RGBa BOX resize (an integer premultiplied pipeline), not
    geom's float box average, so edge pixels can differ by
    rounding from geom's result — accepted for the chip guard,
    which only needs the guard's shape, not geom's exact pixels."""
    Image, *_ = _pil()
    im = im.convert("RGBA")
    size = (max(1, int(size[0])), max(1, int(size[1])))
    if size == im.size:
        return im
    if size[0] >= im.size[0] and size[1] >= im.size[1]:
        return im.resize(size, Image.Resampling.NEAREST)
    return im.convert("RGBa").resize(size, Image.Resampling.BOX).convert("RGBA")


def _f(path: str, size: int, weight: str = "Bold"):
    _, _, _, _, ImageFont = _pil()
    f = ImageFont.truetype(path, size) if path else ImageFont.load_default(size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def chip(text: str, sub: str, fg, font: str, h: int, path: Path) -> None:
    """Label chip: big word, small subline, dark rounded plate with an
    accent bar and a soft shadow."""
    Image, _, ImageDraw, ImageFilter, _ = _pil()
    k = h / 720
    f1, f2 = _f(font, int(64 * k)), _f(font, int(30 * k), "Medium")
    pw = int(max(300 * k, f1.getbbox(text)[2] + 60 * k, f2.getbbox(sub)[2] + 60 * k)) if sub else int(max(300 * k, f1.getbbox(text)[2] + 60 * k))
    ph, m = int((128 if sub else 92) * k), int(12 * k)
    im = Image.new("RGBA", (pw + 2 * m, ph + 2 * m), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((m + 2, m + 4, pw + m + 2, ph + m + 4), int(18 * k), fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6 * k)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((m, m, pw + m, ph + m), int(18 * k), fill=INK)
    d.rounded_rectangle((m, m, m + int(10 * k), ph + m), int(5 * k), fill=fg)
    d.text((m + 32 * k, m + 6 * k), text, font=f1, fill=fg)
    if sub:
        d.text((m + 34 * k, m + 84 * k), sub, font=f2, fill=(230, 225, 210, 220))
    im.save(path)


def grip(h: int, path: Path) -> int:
    """Divider: soft glow, 4 px line, round grip with arrows; returns
    its width."""
    Image, _, ImageDraw, ImageFilter, _ = _pil()
    k = h / 720
    hw, r = int(120 * k) // 2 * 2, int(30 * k)
    im = Image.new("RGBA", (hw, h), (0, 0, 0, 0))
    g = Image.new("RGBA", (hw, h), (0, 0, 0, 0))
    ImageDraw.Draw(g).rectangle((hw // 2 - 6, 0, hw // 2 + 6, h), fill=(0, 0, 0, 140))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(8 * k)))
    d = ImageDraw.Draw(im)
    d.rectangle((hw // 2 - 2, 0, hw // 2 + 1, h), fill=(255, 244, 214, 255))
    cy = h // 2
    d.ellipse((hw // 2 - r, cy - r, hw // 2 + r, cy + r), fill=(255, 244, 214, 255), outline=(40, 30, 20, 255), width=max(2, int(3 * k)))
    for s in (-1, 1):
        x0 = hw // 2 + s * 6 * k
        d.polygon([(x0 + s * 14 * k, cy), (x0, cy - 10 * k), (x0, cy + 10 * k)], fill=(40, 30, 20, 255))
    im.save(path)
    return hw


def card(title: str, sub: str, font: str, w: int, h: int, path: Path) -> None:
    """Draw a native-size end card; fit both lines inside its width,
    including portrait."""
    Image, _, ImageDraw, ImageFilter, _ = _pil()
    k = h / 720
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    t, s = _f(font, int(92 * k)), _f(font, int(44 * k), "Medium")
    while t.getbbox(title)[2] > w * 0.9 and t.size > 12:
        t = _f(font, max(12, t.size - 2))
    while sub and s.getbbox(sub)[2] > w * 0.9 and s.size > 12:
        s = _f(font, max(12, s.size - 2), "Medium")
    tw, sw = t.getbbox(title)[2], s.getbbox(sub)[2] if sub else 0
    gap = min(142 * k, t.size * 1.55)
    y = int((h - (gap + s.size if sub else t.size)) / 2)
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text(((w - tw) // 2 + 4, y + 4), title, font=t, fill=(0, 0, 0, 220))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5 * k)))
    d = ImageDraw.Draw(im)
    d.text(((w - tw) // 2, y), title, font=t, fill=GOLD)
    if sub:
        d.line(((w - min(360 * k, w * 0.65)) // 2, y + gap - s.size * 0.4, (w + min(360 * k, w * 0.65)) // 2, y + gap - s.size * 0.4), fill=GOLD[:3] + (180,), width=2)
        d.text(((w - sw) // 2, y + gap), sub, font=s, fill=(240, 235, 220, 255))
    im.save(path)


def _ease_expr(t0: float, d: float) -> str:
    p = "clip((t-%.3f)/%.3f,0,1)" % (t0, max(d, 0.001))
    return "(%s*%s*%s*(%s*(%s*6-15)+10))" % ((p,) * 5)


def _ease(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def _t_at(frac: float, hold: float, sweep: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if _ease(m) < frac else (lo, m)
    return hold + sweep * lo


# (major, minor) ffmpeg versions recorded dropping a frame when
# settb re-bases a stream: on 6.1 the end-card backdrop trim in
# wipe() — a grab of the comparison's last frame — came up empty,
# because its start sat past the final frame once the drop landed,
# leaving the end card blank and the xfade stuck at its offset.
_DROP_FRAME_FFMPEG = ((6, 1),)


def _end_backdrop(version: tuple[int, ...] | None) -> tuple[int, str | None]:
    """How many frames before the comparison's end its end-card
    backdrop trim starts, and a plain-words notice or None.

    Two frames on a version recorded dropping one at settb (the
    trim then still holds a frame after the drop) — and two when
    the version could not be read, because an unread version cannot
    rule the drop out; that case also earns the notice, since the
    render proceeds on a guard whose calibration is unknown rather
    than refusing a wipe that likely works. One frame — the plain
    last-frame grab — on any other version: no drop is recorded
    there, and the trim start is inclusive, so the final frame is
    the backdrop."""
    if version is None:
        return 2, (
            "ffmpeg's version could not be read, so this end card uses "
            "the guarded two-frame backdrop trim: ffmpeg 6.1 drops a "
            "frame when it re-bases a stream, which can leave an end "
            "card empty, and an unread version cannot rule that out."
        )
    if tuple(version[:2]) in _DROP_FRAME_FFMPEG:
        return 2, None
    return 1, None


def wipe(before: Path, after: Path, out: Path, labels=("BEFORE", "AFTER"), subs=("", ""), hold: float = 1.2, sweep: float = 1.6,
         hold_b: float = 2.2, end: tuple[str, str] | None = None, end_sec: float = 1.8, font: str = "", record: bool = True, identity: bool = True) -> dict:
    """One eased sweep (after revealed from the left), chip crossfade at
    the middle, optional end card. Returns timings; with an end card
    on an ffmpeg whose version could not be read, the timings also
    carry a plain-words "notice" entry (see _end_backdrop)."""
    a = info(before)
    w, h, fps = a["w"] - a["w"] % 2, a["h"] - a["h"] % 2, round(float(a["fps"])) or 30
    font = _font(font)
    t1 = hold + sweep
    clip = max(t1 + hold_b, 0.5)
    total = clip + (end_sec if end else 0.0)
    x_lo, x_hi = _t_at(0.30, hold, sweep), _t_at(0.70, hold, sweep)
    fd = max(0.3, x_hi - x_lo)
    notice = None
    e = _ease_expr(hold, sweep)
    norm = "scale=%d:%d:flags=lanczos,setsar=1,fps=%d,tpad=stop_mode=clone:stop_duration=%.2f,trim=duration=%.3f,setpts=PTS-STARTPTS" % (w, h, fps, clip, clip)
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        _chips(T, w, h, labels, subs, font)
        hw = grip(h, T / "g.png")
        pngs = [T / "g.png", T / "a.png", T / "b.png"]
        lx = int(30 * min(w, h) / 720)
        fc = (f"[0:v]{norm}[a];[1:v]{norm}[b];"
              f"color=c=black:s={w}x{h}:r={fps}:d={clip:.3f}[k];color=c=white:s={w}x{h}:r={fps}:d={clip:.3f}[wt];"
              f"[k][wt]overlay=x='W*{e}-W':eval=frame,format=gray[m];[b]format=yuva420p[ba];[ba][m]alphamerge[bm];[a][bm]overlay=0:0[w0];"
              f"[2:v]fps={fps},trim=duration={clip:.3f},format=rgba,fade=t=in:st={max(hold - 0.25, 0):.3f}:d=0.25:alpha=1,"
              f"fade=t=out:st={t1:.3f}:d=0.3:alpha=1[hd];[w0][hd]overlay=x='W*{e}-{hw // 2}':y=0:eval=frame[w1];"
              "")
        fc += _identity_filter(fps, clip, hold, sweep, end, lx) if identity else "[w1]null"

        if end:
            card(end[0], end[1], font, w, h, T / "e.png")
            pngs.append(T / "e.png")
            # The backdrop trim's start is version business, not a
            # constant: _end_backdrop reads the probed ffmpeg version
            # and guards the settb frame drop where it is recorded.
            margin, notice = _end_backdrop(ffmpeg_version())
            fc += (f"[cmp];[cmp]fps={fps},settb=1/{fps},split[cA][cB];[cB]trim=start={max(0.0, clip - margin / fps):.3f},setpts=PTS-STARTPTS,"
                   f"tpad=stop_mode=clone:stop_duration={end_sec:.2f},trim=duration={end_sec:.3f},gblur=sigma={14 * h / 720:.1f},eq=brightness=-0.18:saturation=0.8[eb];"
                   f"[5:v]fps={fps},trim=duration={end_sec:.3f},format=rgba,fade=t=in:st=0.15:d=0.45:alpha=1[ec];[eb][ec]overlay=0:0,fps={fps},settb=1/{fps}[en];"
                   f"[cA][en]xfade=transition=fade:duration=0.4:offset={clip - 0.4:.3f}")
            total -= 0.4
        fc += ",format=yuv420p[o]"
        loops = [x for p in pngs for x in ("-loop", "1", "-framerate", str(fps), "-t", "%.2f" % (clip + end_sec), "-i", str(p))]
        _run(["-i", str(before), "-i", str(after), *loops, "-filter_complex", fc, "-map", "[o]", "-an", *H264, "-r", str(fps), str(out)])
    if record:
        recipe(out, before, after, labels=list(labels), subs=list(subs), hold=hold, sweep=sweep,
               hold_b=hold_b, end=list(end) if end else None, end_sec=end_sec, font=font)
    result = {"sec": round(total, 2), "swap": [round(x_lo, 2), round(x_lo + fd, 2)], "end": bool(end)}
    if notice:
        result["notice"] = notice
    return result


def recipe(out: Path, before: Path, after: Path, **options) -> None:
    """Keep clean-source provenance beside a baked comparison; never
    infer it from pixels/names."""
    out.with_suffix(".comparison.json").write_text(json.dumps({
        "before": str(before.resolve()), "after": str(after.resolve()),
        "source_sha256": _digest(out), "clean_sha256": [_digest(before), _digest(after)], **options}, indent=2) + "\n", encoding="utf-8")


def identity_space(w: int, h: int) -> int:
    """Bottom occupancy of a native comparison chip, including its
    subline/margin."""
    return int(min(w, h) * 182 / 720) + 6


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _chips(T: Path, w: int, h: int, labels, subs, font: str) -> None:
    """Shared width-fitted assets for baked and deferred native identity
    layers."""
    Image, *_ = _pil()
    for k, name in enumerate(("a.png", "b.png")):
        chip(labels[k], subs[k], COL[k], font, min(w, h), T / name)
        with Image.open(T / name) as image:
            if image.width > w * 0.9:
                resize_rgba(image, (int(w * 0.9), max(1, round(image.height * w * 0.9 / image.width)))).save(T / name)


def _identity_filter(fps, clip, hold, sweep, end, lx, inputs=(3, 4), span=None, offset=0) -> str:
    x_lo, x_hi = _t_at(0.30, hold, sweep), _t_at(0.70, hold, sweep)
    fd = max(0.3, x_hi - x_lo)
    span = clip if span is None else span
    shift = f",trim=start={offset},setpts=PTS-STARTPTS" if offset else ""
    return (f"[{inputs[0]}:v]fps={fps},trim=duration={span:.3f},format=rgba,fade=t=in:st=0.15:d=0.3:alpha=1,fade=t=out:st={x_lo:.3f}:d={fd:.3f}:alpha=1{shift}[la];"
            f"[{inputs[1]}:v]fps={fps},trim=duration={span:.3f},format=rgba,fade=t=in:st={x_lo + fd * 0.4:.3f}:d={fd * 0.6:.3f}:alpha=1"
            + (f",fade=t=out:st={clip - 0.6:.3f}:d=0.3:alpha=1" if end else "") + shift + "[lb];"
            f"[w1][la]overlay=x='{lx}-{lx * 4 // 3}*(1-clip((t-0.15)/0.3,0,1))':y=H-h-{lx}[w2];"
            f"[w2][lb]overlay=x={lx}:y=H-h-{lx}")


def identities(src: Path, out: Path, comparison: dict) -> Path:
    """Draw native identity LAST, above callout fallback positions, with
    original trim timing."""
    i = info(src)
    d = comparison
    offset = d.get("trim", [0])[0]
    hold, sweep = d.get("hold", 1.2), d.get("sweep", 1.6)
    clip = hold + sweep + d.get("hold_b", 2.2)
    fps = round(i["fps"]) or 30
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        _chips(T, i["w"], i["h"], d.get("labels", ("BEFORE", "AFTER")), d.get("subs", ("", "")), _font(d.get("font", "")))
        fc = "[0:v]null[w1];" + _identity_filter(fps, clip, hold, sweep, d.get("end"), int(30 * min(i["w"], i["h"]) / 720), (1, 2), span=i["sec"] + offset + 0.1, offset=offset)
        fc += ",setpts=PTS-STARTPTS,format=yuv420p[o]"
        loops = [x for p in (T / "a.png", T / "b.png") for x in ("-loop", "1", "-framerate", str(fps), "-t", str(i["sec"] + offset + 0.1), "-i", str(p))]
        _run(["-i", str(src), *loops, "-filter_complex", fc, "-map", "[o]", "-an", "-t", str(i["sec"]), "-r", str(fps), *H264, str(out)])
    return out
