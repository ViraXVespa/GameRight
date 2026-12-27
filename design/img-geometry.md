# imglib geometry, sizing, and the pixel grid

Status: current plan
Read when: imglib's geometry design — how images are sized, fitted, and shrunk without losing pixel art

`imglib.geom` holds the geometry helpers (bbox, crop, fit, scale, flip, grid split), standing on `imgio` (load/save, the MAGENTA plate constant). Its rules exist because the library's subjects are pixel art and keyed sprites, where a careless resize destroys the two things the art is: exact interior pixels and honest alpha edges.

## The sizing doctrine

- **Nearest-neighbour is only for sizing up.** Sizing down is one premultiplied box (area) average: each output pixel is the exact mean of its fractional footprint, so alpha is true coverage and invisible colour never bleeds into the edge.
- **The hard-edge rule is the alpha policy, applied once at output scale.** `geom.alpha` names three policies — `soft`, `crisp`, `hard` — with crisp's band pinned (coverage under 0.12 goes clear, over 0.88 goes opaque, the anti-aliased middle stays). A fit applies the policy at the end, at the final scale, never as an intermediate step whose output a second sizing would smear.
- **`fit_like` shrinks with `shrink_art`.** Fitting an image to a like image's box keeps interiors exact (see the band, below) instead of averaging them.

## The band shrink

`imglib.band` is the shrink that keeps pixel art: box average for alpha and the edge band, exact nearest source pixels inside. The band follows each boundary — a plain anti-aliased rim (partial halo 1 px deep) gets the base depth; where the halo is deeper (a glow), the band walks inward along the distance gradient while each step keeps moving the colour the same way by at least the ramp step, and stops at the first reversal or plateau, the glow's most solid point. Bands are median-smoothed along the boundary and carried inward from the nearest boundary pixel; opaque output pixels further in than their band take the nearest-neighbour source pixel, so interiors stay exact. The band serves the keyer and the interior checks as well as the shrink.

## The pixel grid

Generated pixel art is not on a fixed lattice: cells drift a pixel too big or small, and the grid starts at any phase. `imglib.grid` therefore detects each image's own grid — per axis, cell boundaries found from gradient-projection peaks fitted locally around period steps — seeded by `geom`'s uniform pitch/phase detection (luma combs per tile) when that is confident, and refined into the art's own per-cell edges. `sample` reads one colour per detected cell (the cell's most common colour); `fill` paints it back. `geom.fit` consults the detected grid the same way: a grid sets the scale only when its pitch is within tolerance (1.5%) of the fit, so the body size is kept unless the art's own lattice speaks clearly.
