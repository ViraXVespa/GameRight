"""Golden-set keying regression — the demo's keytest, ported standalone.

Each golden (tests/golden/) is a source plate: a synthetic RGB painting
of a subject on a clean magenta plate. Its truth matte (truth/<name>.png)
is the keyer's output on that source plate, made once by
generate_golden.py — the same way the demo made its truths
(`media.py keytest --make-truth`) and for the same reason: the truths
pin the keyer's behaviour, they are not hand-painted ground truth.

The test composites each truth over a hard synthetic plate (the demo
keytest's recipe, verbatim: magenta drifting across the picture,
B 153..243, a luma gradient, pixel noise, JPEG q80) and keys it again
with imglib.matte. Checks, with the demo's limits (golden/keytest_expect.json,
"default" plus per-name overrides):

  sad          mean |alpha - truth| over the truth's edge band, full size
  area         the same at output scale (both shrunk by the premultiplied
               box; the standalone output scale is a fixed half size —
               the demo scaled to each subject's live still, and the
               standalone goldens have no live still)
  edge         mean sub-pixel edge position error at output scale, px
               (metric ported from the demo's rekey_all_stills.metrics)
  halo         visible partial pixels still plate-coloured at output scale
  inner_mad    mean |RGB| inside the edge band after the fit shrink
               (geom.shrink_art) vs nearest-sampled truth
  inner_detail Laplacian energy there over truth's, a minimum (an
               averaging shrink reads about 0.6)
  real         mean |alpha - truth| of the key of the source plate
               itself: drift of the current keyer against the pinned truth
  repeat       keying twice gives identical bytes

The demo keytest also wrote diagnostic sheets; the test keeps the
numbers and drops the sheets.

What this golden set can and cannot prove (F-091):

  CAN — that the keyer's behaviour on these four plates has not
        drifted past the limits above. Every metric compares the
        keyer against the keyer: the truths are its own earlier
        output, `real` is its drift on the source plates, `repeat`
        is determinism. As a drift alarm the set is exact.
  CANNOT — that the keyer is right anywhere. A systematically wrong
        keyer regenerates identical truths and passes forever; no
        golden compares an alpha or a colour against a value known
        independently of the keyer.

The independent check stood in a companion suite: a scene
composited from known colours at known alphas over a known plate,
so the correct keying was known by construction, before the keyer
ran. That suite was cut under #2028 — no true catch, and this file
already invokes the keyer it checked — so the CANNOT above stands
unanswered in the tree: this set is a drift alarm, not a proof of
rightness.
"""
from __future__ import annotations

import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

try:
    import cv2
    import numpy as np
    from PIL import Image

    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False

GOLDEN = Path(__file__).resolve().parent / "golden"
NAMES = ("nail", "tree", "crack", "wisp")
OUT_SCALE = 0.5  # the standalone output scale (see module docstring)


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


def run_one(name: str) -> dict:
    from imglib import matte

    truth = Image.open(GOLDEN / "truth" / f"{name}.png").convert("RGBA")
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
    real, _ = matte.key(Image.open(GOLDEN / "sources" / f"{name}.png"))
    r["real"] = round(float(np.abs(np.asarray(real)[..., 3].astype(np.float32) - ta)[band].mean() / 255.0), 4)
    r["repeat"] = np.asarray(keyed).tobytes() == np.asarray(again).tobytes()
    return r


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class Keytest(unittest.TestCase):
    def test_golden_set_within_demo_limits(self):
        expect = json.loads((GOLDEN / "keytest_expect.json").read_text(encoding="utf-8"))
        failures = []
        for name in NAMES:
            r = run_one(name)
            lim = {**expect["default"], **expect.get(name, {})}
            bad = [k for k in ("sad", "area", "edge", "halo", "real", "inner_mad") if r[k] > lim[k]]
            bad += ([] if r["inner_detail"] >= lim["inner_detail"] else ["inner_detail"])
            bad += ([] if r["repeat"] else ["repeat"])
            if bad:
                failures.append(f"{name}: " + " ".join(f"{k}={r[k]} (limit {lim[k]})" for k in bad))
        self.assertEqual(failures, [], "golden keying regression:\n" + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
