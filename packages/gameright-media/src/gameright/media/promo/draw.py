from __future__ import annotations
from pathlib import Path
from ..clip import H264, ClipError, _font, _run, ffmpeg_version, info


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
