"""img keytest: golden-set keying regression against truth mattes.

Restored from the demo's `media.py keytest` (tools/lib/media/keytest.py)
as a command over the golden set the img tests already carry. Each
truth matte is composited over a hard synthetic plate and keyed again;
the metrics and limits are the demo's. Generalised: the golden folder
(`--golden DIR`, holding truth/, sources/ and keytest_expect.json) and
the expected-values file (`--expect FILE`) are named by the caller; with
neither, the golden set shipped beside the img tests is used when it is
there. A missing golden folder, truth or expectations file says so
plainly and checks nothing. `--make-truth` rewrites the truths from the
current key of the source plates.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

from gameright.core.found import Found

try:
    import cv2
    import numpy as np
    from PIL import Image

    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False

SHIPPED = Path(__file__).resolve().parents[4] / "tests" / "golden"
OUT_SCALE = 0.5


def synthetic(truth: Image.Image, seed: int = 7) -> Image.Image:
    """truth over a drifting, noisy magenta plate, then a JPEG q80 round trip. (Demo keytest, verbatim.)"""
    t = np.asarray(truth, np.float32)
    h, w = t.shape[:2]
    y, x = np.mgrid[:h, :w].astype(np.float32)
    u, v = x / max(1, w - 1), y / max(1, h - 1)
    plate = np.dstack([235 - 25 * v, 10 + 20 * u * v, 153 + 90 * u])  # B 153..243, R and G drift too
    plate += np.random.default_rng(seed).normal(0, 3.0, plate.shape)
    a = t[..., 3:] / 255.0
    comp = np.clip(t[..., :3] * a + plate * (1 - a), 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(comp).save(buf, "JPEG", quality=80)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def _band(ta: np.ndarray) -> np.ndarray:
    soft = (ta < 255).astype(np.uint8) & (cv2.dilate((ta > 0).astype(np.uint8), np.ones((9, 9), np.uint8)))
    return cv2.dilate(soft, np.ones((9, 9), np.uint8)).astype(bool) & cv2.dilate(
        (ta > 0).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)


EDGE_CAP = 2.0  # px: one edge position error counts at most this


def _edges(a, axis: int):
    """Sub-pixel x of the half-coverage crossings along each row (axis 1) or column (axis 0): first and last.
    (Ported from the demo's rekey_all_stills.)"""
    a = (a if axis == 1 else a.T).astype(np.float32) / 255.0
    pos = []
    for r in a:
        idx = np.nonzero(r >= 0.5)[0]
        if len(idx) == 0:
            pos.append((np.nan, np.nan))
            continue
        i, j = idx[0], idx[-1]
        left = i - (r[i] - 0.5) / max(r[i] - r[i - 1], 1e-3) if i > 0 else float(i)
        right = j + (r[j] - 0.5) / max(r[j] - r[j + 1], 1e-3) if j < len(r) - 1 else float(j)
        pos.append((left, right))
    return np.array(pos)


def metrics(out, exact) -> dict:
    """area / edge / halo of `out` against `exact` at the same scale and placement.
    (Ported from the demo's rekey_all_stills.metrics.)"""
    o = np.asarray(out.convert("RGBA")).astype(np.int32)
    e = np.asarray(exact.convert("RGBA")).astype(np.int32)
    oa, ea = o[..., 3], e[..., 3]
    band = ((oa > 0) & (oa < 255)) | ((ea > 0) & (ea < 255))
    d = np.abs(oa - ea)[band] / 255.0
    errs = []
    for ax in (0, 1):
        x, y = _edges(oa, ax), _edges(ea, ax)
        m = ~np.isnan(x) & ~np.isnan(y)
        errs.append(np.minimum(np.abs(x - y)[m], EDGE_CAP))
    err = np.concatenate(errs)
    part = (oa > 16) & (oa < 240)
    ex = np.minimum(o[..., 0], o[..., 2]) - o[..., 1]
    return {"area": round(float(d.mean()) if d.size else 0.0, 4),
            "edge": round(float(err.mean()) if err.size else 0.0, 3),
            "halo": round(float((part & (ex > 24)).sum()) / max(1, int(part.sum())), 4)}


def _small(im: Image.Image, truth: Image.Image) -> Image.Image:
    """The image cropped to the truth's footprint and shrunk to output scale."""
    from imglib import geom

    box = truth.getbbox()
    c = im.crop(box)
    return geom.resize_rgba(c, (max(1, round(c.width * OUT_SCALE)), max(1, round(c.height * OUT_SCALE))))


def _interior(keyed: Image.Image, truth: Image.Image) -> dict:
    """Interior detail after the fit shrink (geom.shrink_art), as in the demo keytest."""
    from imglib import band as bandlib
    from imglib import geom

    box = truth.getbbox()
    size = (max(1, round((box[2] - box[0]) * OUT_SCALE)), max(1, round((box[3] - box[1]) * OUT_SCALE)))
    sk = np.asarray(geom.shrink_art(keyed.crop(box), size), np.float32)
    nt = np.asarray(truth.crop(box).resize(size, Image.Resampling.NEAREST), np.float32)
    inner, _ = bandlib.band_info(sk[..., 3].astype(np.uint8), sk[..., :3])
    inner &= nt[..., 3] == 255
    if int(inner.sum()) < 16:
        return {"inner_mad": 0.0, "inner_detail": 1.0}
    lap = lambda a: float(np.abs(cv2.Laplacian(
        cv2.cvtColor(a[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32),
        cv2.CV_32F))[inner].mean())
    return {"inner_mad": round(float(np.abs(sk[..., :3] - nt[..., :3])[inner].mean()), 2),
            "inner_detail": round(lap(sk) / max(lap(nt), 1e-6), 3)}


def run_one(golden: Path, name: str) -> dict:
    from imglib import matte

    truth = Image.open(golden / "truth" / f"{name}.png").convert("RGBA")
    ta = np.asarray(truth)[..., 3].astype(np.float32)
    plate = synthetic(truth)
    keyed, _ = matte.key(plate)
    again, _ = matte.key(plate)
    ka = np.asarray(keyed)[..., 3].astype(np.float32)
    band = _band(ta)
    r = {"sad": round(float(np.abs(ka - ta)[band].mean() / 255.0), 4)}
    st, sk = _small(truth, truth), _small(keyed, truth)
    m = metrics(sk, st)
    r.update(area=m["area"], edge=m["edge"], halo=metrics(sk, sk)["halo"])
    r.update(_interior(keyed, truth))
    real, _ = matte.key(Image.open(golden / "sources" / f"{name}.png"))
    r["real"] = round(float(np.abs(np.asarray(real)[..., 3].astype(np.float32) - ta)[band].mean() / 255.0), 4)
    r["repeat"] = np.asarray(keyed).tobytes() == np.asarray(again).tobytes()
    return r



def _names(golden: Path) -> list[str]:
    truth = golden / "truth"
    return sorted(p.stem for p in truth.glob("*.png")) if truth.is_dir() else []


def keytest(golden_arg: str | None, expect_arg: str | None, only: str | None, make_truth: bool) -> Found:
    golden = Path(golden_arg).expanduser() if golden_arg else SHIPPED
    if not golden.is_dir():
        return Found(lines=[f"img keytest: no golden folder at {golden}; pass --golden DIR (holding truth/, sources/ and keytest_expect.json). Nothing was checked."], status="FAIL")
    if not HAVE_DEPS:
        return Found(lines=["img keytest: numpy, Pillow or OpenCV is not installed. Nothing was checked."], status="FAIL")
    names = _names(golden)
    if only:
        want = [n for n in only.split(",") if n]
        bad = [n for n in want if n not in names]
        if bad:
            return Found(lines=[f"img keytest: unknown golden names: {', '.join(bad)} (have {', '.join(names) or 'none'}). Nothing was checked."], status="FAIL")
        names = want
    if not names:
        return Found(lines=[f"img keytest: no truth mattes in {golden / 'truth'}. Nothing was checked."], status="FAIL")
    if make_truth:
        from imglib import matte

        written = []
        for n in names:
            src = golden / "sources" / f"{n}.png"
            if not src.is_file():
                return Found(lines=[f"img keytest: no source plate {src}. No truth was rewritten."], status="FAIL")
            matte.key(Image.open(src))[0].save(golden / "truth" / f"{n}.png")
            written.append(n)
        return Found(lines=[f"wrote {len(written)} truth mattes to {golden / 'truth'}"], status="PASS", fields={"truths": len(written)})
    expect_path = Path(expect_arg).expanduser() if expect_arg else golden / "keytest_expect.json"
    if not expect_path.is_file():
        return Found(lines=[f"img keytest: no expected-values file at {expect_path}; pass --expect FILE. Nothing was checked."], status="FAIL")
    try:
        exp = json.loads(expect_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return Found(lines=[f"img keytest: {expect_path} is not valid JSON: {exc}. Nothing was checked."], status="FAIL")
    lines, fails = [], 0
    for n in names:
        if not (golden / "sources" / f"{n}.png").is_file():
            return Found(lines=[f"img keytest: no source plate {golden / 'sources' / (n + '.png')}. Nothing was checked."], status="FAIL")
        r = run_one(golden, n)
        lim = {**exp.get("default", {}), **exp.get(n, {})}
        missing = [k for k in ("sad", "area", "edge", "halo", "real", "inner_mad", "inner_detail") if k not in lim]
        if missing:
            return Found(lines=[f"img keytest: {expect_path} has no limit for {', '.join(missing)} ({n}). Nothing was judged."], status="FAIL")
        f = [k for k in ("sad", "area", "edge", "halo", "real", "inner_mad") if r[k] > lim[k]]
        f += ([] if r["inner_detail"] >= lim["inner_detail"] else ["inner_detail"]) + ([] if r["repeat"] else ["repeat"])
        fails += bool(f)
        lines.append(f"{'FAIL' if f else 'ok  '} {n}: " + " ".join(f"{k}={v}" for k, v in r.items()) + (f"  ({','.join(f)})" if f else ""))
    return Found(lines=lines, status="FAIL" if fails else "PASS", fields={"checked": len(names), "fails": fails})


def keytest_cmd(ctx) -> tuple[str, dict]:
    a = ctx.args
    found = keytest(getattr(a, "golden", None), getattr(a, "expect", None), getattr(a, "only", None), bool(getattr(a, "make_truth", False)))
    ctx.out.extend(found.lines)
    return found.status, found.fields
