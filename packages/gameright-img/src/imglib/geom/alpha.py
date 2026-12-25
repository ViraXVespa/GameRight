from __future__ import annotations
import numpy as np
from PIL import Image


POLICIES = ("soft", "crisp", "hard")


CRISP_LO, CRISP_HI = 0.12, 0.88  # crisp: coverage under/over these goes clear/opaque; the anti-aliased middle stays


def alpha_policy(im: Image.Image, policy: str = "crisp") -> Image.Image:
    """The one final alpha rule, at output scale. soft: coverage as is (glows, fx). crisp: near-clear and near-opaque
    coverage snaps, the middle (edge anti-aliasing) stays. hard: one threshold at half coverage (1-bit sprites)."""
    if policy not in POLICIES:
        raise ValueError(f"alpha policy {policy!r} not in {POLICIES}")
    o = np.array(im.convert("RGBA"))
    if policy != "soft":
        a = o[..., 3].astype(np.float32) / 255.0
        if policy == "hard":
            a = (a >= 0.5).astype(np.float32)
        else:
            a = np.where(a < CRISP_LO, 0.0, np.where(a > CRISP_HI, 1.0, (a - CRISP_LO) / (CRISP_HI - CRISP_LO)))
        o[..., 3] = np.rint(a * 255.0).astype(np.uint8)
    o[o[..., 3] == 0] = 0
    return Image.fromarray(o, "RGBA")
