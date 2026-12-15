"""The composite re-check: a finished frame verified against its
inputs (issue #387). The production learned this the hard way — a
polish pass is a full redraw, and a redraw can move subjects and
invent props — so the polished frame is never trusted: it is
measured against the build of record.

The measures, all against the record the build wrote:

- **presence** — inside each layer's footprint (its alpha's mark
  on the masks canvas), the subject's contrast against the plate
  must survive in the final at at least half strength over at
  least 85% of the footprint. A subject the polish dropped or
  replaced with plate scores near zero.
- **size and place** — the surviving subject's box and centroid
  against the record's: a resized subject changes the box, a
  moved one moves both. The tolerances are printed with the
  verdicts; geometry is what is verified, not colour fidelity —
  a polish that recolours a subject in place passes, by design.
- **the plate outside the subjects** — outside every footprint
  (dilated a few pixels for edge bleed), the final must match
  the flat under the shade model: a smooth multiplicative light
  field (the shade transfer's own shape, fitted loosely) may
  move, nothing else may. An invented prop or a redrawn wall is
  high-frequency content the model cannot explain, and fails.
"""
from __future__ import annotations

from PIL import Image, ImageChops, ImageFilter

TOL = 28            # residual levels the shade model may leave unexplained
COVER = 0.85        # footprint share whose contrast must survive
OUT_SHARE = 0.002   # outside share allowed past TOL


def maxdiff(a: Image.Image, b: Image.Image) -> Image.Image:
    """Per-pixel largest channel difference of two RGB images, L."""
    d = ImageChops.difference(a, b)
    r, g, bl = d.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), bl)


def _count(mask: Image.Image) -> int:
    return mask.histogram()[255]


def _centroid(mask: Image.Image) -> tuple[float, float]:
    """The (x, y) centroid of an L mask's lit pixels, exact."""
    w, h = mask.size
    data = mask.tobytes()
    total = sx = sy = 0
    for y in range(h):
        row = data[y * w:(y + 1) * w]
        s = sum(row)
        if s:
            total += s
            sy += s * y
            sx += sum(v * x for x, v in enumerate(row) if v)
    return sx / total, sy / total


def shade_predict(base: Image.Image, target: Image.Image,
                  lo: float, hi: float) -> Image.Image:
    """``base`` re-lit by the smooth light field that best explains
    ``target``: the luminance ratio, computed on a coarse grid (the
    field is low-frequency by definition), clipped to [lo, hi],
    upscaled smooth. What the field cannot explain is the
    residual the verdicts measure."""
    gw = max(1, min(320, base.width // 8 or 1))
    gh = max(1, round(gw * base.height / base.width))
    bf = base.convert("L").resize((gw, gh), Image.BOX).convert("F")
    tf = target.convert("L").resize((gw, gh), Image.BOX).convert("F")
    # the ratio x128, as an L grid (the clip bounds keep it under 255).
    field = Image.new("L", (gw, gh))
    field.putdata([round(128 * min(hi, max(lo, t / b)))
                   for b, t in zip(bf.get_flattened_data(), tf.get_flattened_data())])
    field = field.resize(base.size, Image.BILINEAR).filter(
        ImageFilter.GaussianBlur(6))
    out = []
    for ch in base.split():
        lit = ImageChops.multiply(ch, field)
        out.append(lit.point(lambda v: min(255, round(v * 255 / 128))))
    return Image.merge(base.mode, out)


def verify(record: dict, plate: Image.Image, flat: Image.Image,
           masks: Image.Image, final: Image.Image) -> tuple[list[str], int, dict]:
    """Measure ``final`` against the build of record. ``plate`` is
    the canvas plate (crop + scale, no subjects, no shadows).
    Returns (lines, problems, fields)."""
    lines: list[str] = []
    problems = 0
    found = 0
    canvas = tuple(record["canvas"])
    if final.size != canvas:
        lines.append(f"canvas: FAIL — the frame is {final.width}x"
                     f"{final.height}; the record's canvas is "
                     f"{canvas[0]}x{canvas[1]}")
        return lines, 1, {"problems": 1, "found": 1}
    d_flat = maxdiff(flat, plate)
    d_fin = maxdiff(final, plate)
    doubled = d_fin.point(lambda v: min(255, 2 * v))
    lost = ImageChops.subtract(d_flat, doubled).point(
        lambda v: 255 if v > 0 else 0)
    rows = []
    for i, layer in enumerate(record["layers"]):
        found += 1
        foot = masks.point(lambda v, i=i: 255 if v == i + 1 else 0)
        total = _count(foot)
        lid = layer["id"]
        if not total:
            lines.append(f"layer {lid}: FAIL — the masks canvas carries "
                         "no footprint for it; the build of record does "
                         "not carry the subject")
            problems += 1
            continue
        gone = ImageChops.multiply(foot, lost)
        coverage = 1 - _count(gone) / total
        kept = ImageChops.subtract(foot, gone)
        box = kept.getbbox()
        rec_box = layer["footprint"]["box"]
        drift = size_bad = None
        if box:
            cx, cy = _centroid(kept.crop(box))
            cx, cy = cx + box[0], cy + box[1]
            rx, ry = layer["footprint"]["centroid"]
            drift = ((cx - rx) ** 2 + (cy - ry) ** 2) ** 0.5
            size_bad = (abs((box[3] - box[1]) - rec_box[3]) >
                        max(3, 0.05 * rec_box[3])
                        or abs((box[2] - box[0]) - rec_box[2]) >
                        max(3, 0.05 * rec_box[2]))
        diag = (rec_box[2] ** 2 + rec_box[3] ** 2) ** 0.5
        drift_tol = max(6.0, 0.03 * diag)
        ok = coverage >= COVER and drift is not None and drift <= drift_tol \
            and not size_bad
        if not ok:
            problems += 1
        rows.append({"id": lid, "coverage": round(coverage, 4),
                     "drift_px": None if drift is None else round(drift, 1)})
        why = (f"coverage {coverage:.3f} (floor {COVER})"
               if coverage < COVER else
               "the subject is not measurable in the frame"
               if drift is None else
               f"centroid drift {drift:.1f}px (tolerance {drift_tol:.1f}px)"
               if drift > drift_tol else
               f"box {box[2] - box[0]}x{box[3] - box[1]} against the "
               f"record's {rec_box[2]}x{rec_box[3]}")
        if ok:
            lines.append(f"layer {lid}: PASS — stands at its record "
                         f"place and size ({why})")
        else:
            lines.append(f"layer {lid}: FAIL — {why}")
    found += 1
    union = masks.point(lambda v: 255 if v else 0).filter(
        ImageFilter.MaxFilter(7))
    outside = ImageChops.invert(union)
    predicted = shade_predict(flat, final, 0.40, 1.40)
    residual = maxdiff(final, predicted)
    bad = ImageChops.multiply(
        outside, residual.point(lambda v: 255 if v > TOL else 0))
    share = _count(bad) / max(1, _count(outside))
    ok = share <= OUT_SHARE
    if not ok:
        problems += 1
    lines.append(
        f"plate outside the subjects: {'PASS' if ok else 'FAIL'} — "
        f"{share:.4%} of the plate's pixels changed past what the "
        f"shade model explains (ceiling {OUT_SHARE:.2%})")
    fields = {"problems": problems, "found": found, "layers": rows,
              "outside_bad_share": round(share, 6)}
    return lines, problems, fields
