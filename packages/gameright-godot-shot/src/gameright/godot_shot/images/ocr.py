from __future__ import annotations
import os
import shutil
import subprocess
from pathlib import Path
from gameright.core.found import Found, _clip, _root
from .. import pngimg
from ..imgops import compose_group, crop_region, montage, scale_exact
from ..parse import _box, _float, _floats, _masks


OCR_OK_CONF, OCR_OK_XH, OCR_OK_CONTRAST, OCR_OK_MATCH = 80.0, 9.0, 4.5, 0.8


def tesseract_exe() -> str:
    """The Tesseract binary: $GAMERIGHT_TESSERACT, then PATH (deps.toml)."""
    env = os.environ.get("GAMERIGHT_TESSERACT", "")
    if env and Path(env).is_file():
        return env
    return shutil.which("tesseract") or ""


def _wcag_lum(r: int, g: int, b: int) -> float:
    def lin(c: int) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def ocr_contrast(image: pngimg.Image, words: list[dict]) -> float:
    """WCAG ratio: the luminance tail inside the word boxes (whichever
    tail is further from the background) vs the median of a 4 px ring
    around them — the demo's ocr_core.contrast, on the stdlib codec."""
    if not words:
        return 1.0
    x0 = max(0, min(w["left"] for w in words) - 4)
    y0 = max(0, min(w["top"] for w in words) - 4)
    x1 = min(image.width, max(w["left"] + w["width"] for w in words) + 4)
    y1 = min(image.height, max(w["top"] + w["height"] for w in words) + 4)
    inner: list[float] = []
    ring: list[float] = []
    boxes = [(w["left"], w["top"], w["left"] + w["width"], w["top"] + w["height"]) for w in words]
    area = (x1 - x0) * (y1 - y0)
    stride = max(1, area // 400_000)
    px = image.pixels
    idx = 0
    for y in range(y0, y1):
        row = y * image.width * 4
        for x in range(x0, x1):
            idx += 1
            if idx % stride:
                continue
            inside = any(bx0 <= x < bx1 and by0 <= y < by1 for bx0, by0, bx1, by1 in boxes)
            o = row + x * 4
            lum = _wcag_lum(px[o], px[o + 1], px[o + 2])
            (inner if inside else ring).append(lum)
    if not inner or not ring:
        return 1.0
    ring.sort()
    bg = ring[len(ring) // 2]
    inner.sort()
    lo = inner[int(0.05 * (len(inner) - 1))]
    hi = inner[int(0.95 * (len(inner) - 1))]
    fg = lo if abs(lo - bg) > abs(hi - bg) else hi
    a, b = max(fg, bg), min(fg, bg)
    return round((a + 0.05) / (b + 0.05), 2)


def ocr_x_height(words: list[dict], img_h: int) -> float:
    """Median x-height in px scaled to a 1080-row frame: 0.55 x word
    box height (0.7 for caps/digits, whose cap height stands in)."""
    import statistics

    if not words or img_h <= 0:
        return 0.0
    hs = [
        w["height"] * (0.7 if w["text"].isupper() or not any(c.isalpha() for c in w["text"]) else 0.55)
        for w in words
    ]
    return round(statistics.median(hs) * 1080.0 / img_h, 1)


def ocr_read_region(exe: str, image: pngimg.Image, psm: int) -> list[dict]:
    """Tesseract TSV words (conf >= 0) for one image region; the region
    is upscaled 2x when small so thin UI fonts read (the demo's rule,
    nearest-neighbour here instead of Pillow's Lanczos)."""
    import csv
    import io
    import tempfile

    scale = 2 if image.height < 200 else 1
    src = scale_exact(image, scale) if scale > 1 else image
    with tempfile.TemporaryDirectory() as td:
        probe = Path(td) / "region.png"
        pngimg.write(probe, src)
        try:
            # OMP_THREAD_LIMIT=1: Tesseract's OpenMP threads busy-wait
            # under a shared/throttled CPU quota and a small region can
            # blow the 60 s timeout doing no work; one thread reads it
            # in well under a second.
            proc = subprocess.run(
                [exe, str(probe), "stdout", "--psm", str(psm), "tsv"],
                capture_output=True, timeout=60,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Tesseract timed out after 60s") from exc
    if proc.returncode != 0:
        raise RuntimeError(
            f"Tesseract exited {proc.returncode}: {proc.stderr.decode('utf-8', 'replace')[:300]}"
        )
    words = []
    rows = csv.DictReader(
        io.StringIO(proc.stdout.decode("utf-8", "replace")), delimiter="\t", quoting=csv.QUOTE_NONE
    )
    for row in rows:
        try:
            conf = float(row.get("conf") or -1)
        except ValueError:
            continue
        text = (row.get("text") or "").strip()
        if conf < 0 or not text:
            continue
        try:
            words.append({
                "text": text, "conf": conf,
                **{k: int(int(row[k]) / scale) for k in ("left", "top", "width", "height")},
            })
        except (KeyError, ValueError):
            continue
    return words


def ocr_rate(conf: float, xh: float, con: float, n: int, match: float | None = None) -> str:
    if not n:
        return "fail"
    miss = (
        (conf < OCR_OK_CONF) + (xh < OCR_OK_XH) + (con < OCR_OK_CONTRAST)
        + (2 if match is not None and match < OCR_OK_MATCH else 0)
    )
    return "ok" if miss == 0 else "weak" if miss == 1 else "fail"


def ocr_analyse(exe: str, png: Path, box: tuple[int, int, int, int] | None,
                expect: str, psm: int) -> dict:
    """One PNG (or one box in it) measured: words, confidence, x-height,
    contrast, optional fuzzy match, and the READ rating."""
    import difflib

    image = pngimg.read(png)
    region = image
    if box:
        x, y, w, h = box
        if x < 0 or y < 0 or x + w > image.width or y + h > image.height:
            raise ValueError(f"box {x},{y},{w},{h} is outside the {image.width}x{image.height} image")
        region = crop_region(image, box)
    words = ocr_read_region(exe, region, psm)
    text = " ".join(w["text"] for w in words)
    conf = round(sum(w["conf"] for w in words) / len(words), 1) if words else 0.0
    xh = ocr_x_height(words, image.height)
    con = ocr_contrast(region, words)
    match = None
    if expect:
        if len(expect.split()) > 1:
            a, b = expect.lower().split(), text.lower().split()
        else:
            a, b = expect.lower(), text.lower()
        match = round(difflib.SequenceMatcher(None, a, b).ratio(), 2)
    return {
        "png": str(png), "box": box, "text": text, "words": len(words), "conf": conf,
        "xh": xh, "contrast": con, "match": match,
        "read": ocr_rate(conf, xh, con, len(words), match),
    }


def ocr_format(row: dict) -> str:
    box = ",".join(map(str, row["box"])) if row["box"] else "full"
    m = f" match={row['match']}" if row["match"] is not None else ""
    return (
        f"READ {row['read']} {Path(row['png']).name} box={box} conf={row['conf']} "
        f"xh1080={row['xh']} contrast={row['contrast']}{m} words={row['words']} text={row['text']!r}"
    )


def build_ocr(pngs: list[Path], box_text: str = "", expect: str = "",
              psm: int = 6, min_conf: float = 70.0) -> Found:
    for png in pngs:
        if not png.is_file():
            # Round-15 audit F1: a missing named input is a refusal
            # (FAIL), not INFO — see build_diff.
            return Found(lines=[f"Not a file: {png}. OCR reads PNG files."],
                         status="FAIL", fields={"found": 0})
    box = None
    if box_text:
        box, err = _box(box_text)
        if err:
            return Found(lines=[f"Bad --box: {err}."], status="FAIL", fields={"found": 0})
    exe = tesseract_exe()
    if not exe:
        return Found(
            lines=[
                "Tesseract is not installed (looked at $GAMERIGHT_TESSERACT, "
                "then PATH).",
                "It is a declared, required dependency of these tools (deps.toml): "
                "install it (apt: `sudo apt-get install tesseract-ocr`) and run "
                "`gameright prove deps` to prove the setup. OCR does not skip silently.",
            ],
            status="FAIL",
            fields={"found": 0, "regions": 0},
        )
    rows: list[dict] = []
    try:
        for png in pngs:
            rows.append(ocr_analyse(exe, png, box, expect, psm))
    except (ValueError, RuntimeError, pngimg.PngError) as exc:
        return Found(lines=[f"OCR failed: {exc}"], status="FAIL", fields={"found": 0, "regions": 0})
    bad = [r for r in rows if r["read"] == "fail" or r["conf"] < min_conf]
    lines = [f"# shot ocr: {len(rows)} region(s), min-conf={min_conf}"]
    lines += [ocr_format(r) for r in rows]
    return Found(
        lines=lines,
        status="FAIL" if bad else "PASS",
        fields={"regions": len(rows), "bad": len(bad), "found": 1},
    )


def ocr(ctx) -> tuple[str, dict]:
    args = ctx.args
    min_conf, err = _float(getattr(args, "min_conf", ""), 70.0)
    if err:
        # Round-15 audit F1 sweep: an argument refusal in a file
        # command is FAIL + exit 1 (the round-13 F3 rule); this one
        # still answered INFO.
        ctx.out.line(f"Bad --min-conf: {err}.")
        return "FAIL", {"found": 0}
    found = build_ocr(
        [Path(str(p)).expanduser() for p in (getattr(args, "pngs", None) or [])],
        box_text=str(getattr(args, "box", "") or ""),
        expect=str(getattr(args, "expect", "") or ""),
        psm=int(getattr(args, "psm", 6)) if getattr(args, "psm", None) is not None else 6,
        min_conf=min_conf,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
