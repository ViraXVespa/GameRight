from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _clip, _root
from .. import pngimg
from .pngio import _read_png_or_fail


_SAMPLE_CAP = 100_000


def _luminance(r: int, g: int, b: int) -> float:
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def inspect_facts(image: pngimg.Image, nbytes: int) -> dict:
    """Sampled facts about one image: palette, coverage, luminance."""
    px = image.pixels
    total = image.width * image.height
    stride = max(1, total // _SAMPLE_CAP)
    counts: dict[tuple[int, int, int, int], int] = {}
    sampled = 0
    alpha_clear = 0
    lum_sum = 0.0
    lum_sq = 0.0
    lum_min, lum_max = 1.0, 0.0
    for i in range(0, total, stride):
        o = i * 4
        color = (px[o], px[o + 1], px[o + 2], px[o + 3])
        counts[color] = counts.get(color, 0) + 1
        sampled += 1
        if color[3] == 0:
            alpha_clear += 1
        lum = _luminance(color[0], color[1], color[2])
        lum_sum += lum
        lum_sq += lum * lum
        lum_min = min(lum_min, lum)
        lum_max = max(lum_max, lum)
    mean = lum_sum / sampled if sampled else 0.0
    var = max(0.0, lum_sq / sampled - mean * mean) if sampled else 0.0
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
    # Content box: pixels differing from the top-left (background) pixel.
    bg = (px[0], px[1], px[2], px[3])
    min_x, min_y, max_x, max_y = image.width, image.height, -1, -1
    for yy in range(image.height):
        row = yy * image.width * 4
        for xx in range(image.width):
            o = row + xx * 4
            if (px[o], px[o + 1], px[o + 2], px[o + 3]) != bg:
                if xx < min_x:
                    min_x = xx
                if xx > max_x:
                    max_x = xx
                if yy < min_y:
                    min_y = yy
                if yy > max_y:
                    max_y = yy
    bbox = None
    if max_x >= 0:
        bbox = [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1]
    return {
        "bytes": nbytes,
        "sampled": sampled,
        "colors": len(counts),
        "top": top,
        "alpha_clear_pct": round(100.0 * alpha_clear / sampled, 1) if sampled else 0.0,
        "lum_mean": round(mean, 3),
        "lum_sd": round(var**0.5, 3),
        "lum_min": round(lum_min, 3),
        "lum_max": round(lum_max, 3),
        "contrast_ratio": round((lum_max + 0.05) / (lum_min + 0.05), 2),
        "content_box": bbox,
        "blank": len(counts) <= 2 and var**0.5 < 0.02,
    }


def build_inspect(png: Path, check: str = "all") -> Found:
    if not png.is_file():
        # Round-15 audit F1: a missing named input is a refusal
        # (FAIL), not INFO — see build_diff.
        return Found(lines=[f"Not found: {png}. Inspect reads one PNG file."],
                     status="FAIL", fields={"found": 0})
    image, fail = _read_png_or_fail(png)
    if fail is not None:
        return fail
    facts = inspect_facts(image, png.stat().st_size)
    lines = [f"# shot inspect: {png.name} size={image.width}x{image.height} bytes={facts['bytes']}"]
    if check in ("all", "describe"):
        lines.append(
            f"describe: colors~{facts['colors']} (sampled {facts['sampled']}) "
            f"alpha-clear={facts['alpha_clear_pct']}% content-box={facts['content_box']}"
        )
        palette = " ".join(
            f"#{r:02x}{g:02x}{b:02x}{a:02x}x{n}" for (r, g, b, a), n in facts["top"]
        )
        lines.append(f"  palette (top sampled): {palette}")
    if check in ("all", "contrast"):
        lines.append(
            f"contrast: luminance mean={facts['lum_mean']} sd={facts['lum_sd']} "
            f"range={facts['lum_min']}..{facts['lum_max']} ratio={facts['contrast_ratio']}:1"
        )
    blank = bool(facts["blank"])
    if check in ("all", "blank"):
        lines.append(f"blank: {'yes — the image is (near-)uniform' if blank else 'no — the image has content'}")
    status = "FAIL" if (blank and check in ("all", "blank")) else "PASS"
    return Found(
        lines=lines,
        status=status,
        fields={
            "width": image.width,
            "height": image.height,
            "bytes": facts["bytes"],
            "blank": 1 if blank else 0,
            "contrast_ratio": facts["contrast_ratio"],
            "found": 1,
        },
    )


def inspect(ctx) -> tuple[str, dict]:
    found = build_inspect(
        Path(str(ctx.args.png)).expanduser(),
        str(getattr(ctx.args, "check", "all") or "all"),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
