from __future__ import annotations
import numpy as np
from PIL import Image


def _box_down(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Premultiplied area average (float): each output pixel is the exact mean of its fractional footprint, so alpha
    is true coverage and invisible colour never bleeds into the edge."""
    a = np.asarray(im.convert("RGBA"), np.float32) / 255.0
    prem = a.copy()
    prem[..., :3] *= prem[..., 3:]
    ch = [np.asarray(Image.fromarray(np.ascontiguousarray(prem[..., c])).resize(size, Image.Resampling.BOX), np.float32)
          for c in range(4)]
    out = np.dstack(ch)
    al = out[..., 3:]
    out[..., :3] = np.where(al > 1e-4, out[..., :3] / np.maximum(al, 1e-4), 0.0)
    out = np.clip(np.rint(out * 255.0), 0, 255).astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out, "RGBA")


def resize_rgba(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Scale an RGBA image: nearest when both sides grow, otherwise ONE premultiplied box (area) average. Any hard
    edge rule is applied afterwards, once, by alpha_policy.

    gameright.media.promo.resize_rgba is a deliberate Pillow-only
    twin of this function (media installs without imglib); its
    shrink path rounds through Pillow's integer RGBa pipeline
    instead of _box_down's float average — the divergence is
    named at that site."""
    im = im.convert("RGBA")
    size = (max(1, int(size[0])), max(1, int(size[1])))
    if size == im.size:
        return im
    if size[0] >= im.size[0] and size[1] >= im.size[1]:
        return im.resize(size, Image.Resampling.NEAREST)
    return _box_down(im, size)


def shrink_art(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """resize_rgba, except a shrink keeps the interior: opaque pixels past the edge band (band.py: 2 px, wider along
    a detected glow) are the exact nearest source pixels; alpha and the band are the box average."""
    im = im.convert("RGBA")
    size = (max(1, int(size[0])), max(1, int(size[1])))
    if size == im.size or (size[0] >= im.size[0] and size[1] >= im.size[1]):
        return resize_rgba(im, size)
    from ..band import shrink_keep_interior
    return shrink_keep_interior(im, size, _box_down)


DETAIL_L = 0.15  # shrink_detail: a cell keeps its luminance extreme when it sits this far (0..1) from the cell mean


def shrink_detail(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Shrink that keeps thin high-contrast detail (a 1-cell dark band survives): each cell's alpha is its mean
    coverage; its colour is the opaque pixel furthest in luminance from the cell's mean when that gap is over
    DETAIL_L, else the opaque pixel nearest the mean colour (the cell's dominant tone, no averaging blur)."""
    im = im.convert("RGBA")
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    k = max(1, int(np.ceil(max(im.width / w, im.height / h))))
    a = np.asarray(im.resize((w * k, h * k), Image.NEAREST), np.float32) / 255.0
    b = a.reshape(h, k, w, k, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, k * k, 4)
    op = b[..., 3] >= 0.5
    cov = b[..., 3].mean(-1)
    n = np.maximum(op.sum(-1, keepdims=True), 1)
    mean = (b[..., :3] * op[..., None]).sum(-2) / n
    lum = b[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    mlum = mean @ np.array([0.299, 0.587, 0.114], np.float32)
    gap = np.where(op, np.abs(lum - mlum[..., None]), -1.0)
    near = np.where(op, ((b[..., :3] - mean[:, :, None]) ** 2).sum(-1), np.inf)
    idx = np.where(gap.max(-1) > DETAIL_L, gap.argmax(-1), near.argmin(-1))
    rgb = np.take_along_axis(b[..., :3], idx[..., None, None], 2)[:, :, 0]
    o = np.dstack([rgb, cov])
    o[cov <= 0] = 0
    return Image.fromarray(np.rint(o * 255).astype(np.uint8), "RGBA")


def scale_nearest(im: Image.Image, factor: float | None = None, size: tuple[int, int] | None = None) -> Image.Image:
    """Nearest-neighbour scale by factor or to size."""
    if size is None:
        size = (max(1, round(im.width * float(factor))), max(1, round(im.height * float(factor))))
    return im.resize(size, Image.Resampling.NEAREST)


def shrink(im: Image.Image, cap: int) -> Image.Image:
    """High-quality shrink so the longest side is at most `cap` (returned as is when it already is)."""
    w, h = im.size
    m = max(w, h)
    if m <= cap:
        return im
    s = cap / m
    return resize_rgba(im, (max(1, int(w * s)), max(1, int(h * s))))
