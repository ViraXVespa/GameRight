# The keyer's tuned constants — `imglib.key` plate helpers

Part of [GameRight](../README.md). Companion to
[the keyer constants record](img-keyer-constants.md), which
carries the provenance, the standing keytest oracle, and the
`imglib.matte` constants. This page records the plate helpers
in `imglib.key`. Evidence labels ([code] / [keytest] /
[unrecovered]) are as defined there.

## `imglib.key` — named constants

- **PLATE_HUE = 310.0** — centre hue for the helpers' reference
  search (`background_refs` at ±45° in `plate_mask`, ±36° in
  `plate_border_refs`). A *centre*, where matte's is a *band*;
  310 sits mid-band (275..350). [unrecovered.]
- **LAB_TOL = 20.0** — default Lab (ΔE) tolerance of
  `plate_mask` / `remap_plate`: how far a pixel may sit from a
  plate reference and still be accepted before the hue band and
  flood decide the rest. [unrecovered.]
- **POCKET_FRAC = 0.07** — `fill_pockets`' size cap (share of
  the picture, 64 px floor as in matte): enclosed islands under
  the cap join the plate; over it, only islands whose mean
  distance is within the tight distance join. Compare matte's
  POCKET (4e-3): the mask path is the coarser, older helper.
  [unrecovered.]
- **WAND_DIST = 77.0, TIGHT_DIST = 18.0, MATTE_CUT = 128 —
  dead.** Referenced nowhere in the repo (verified by search,
  2026-12-11). Their live successors are literals:
  `remap_plate`'s `wand_dist` defaults to **48.0**,
  `plate_mask`'s `tight` to **12.0**. Fossils of earlier
  tunings; they control nothing. Recorded so nobody tunes them
  by mistake; removal is a separate change.
- **`remap_plate`'s `min_amount = 0.72` — inert.** Accepted and
  echoed into the info dict, applied to no pixel decision
  (verified by reading the function, 2026-12-11). The mix
  band's real gate is `edge_min = 0.04` on the colour-to-alpha
  amount over the band dilated by `edge = 4` px; solid plate is
  `dist ≤ tol × 1.25`. The arrow set the solid/mix split:
  "Shifting that mix onto the key drew lines on the arrow"
  [code] — only solid plate is repainted to exact #FF00FF; a
  farther mix keeps its drawn RGB.

## `imglib.key` — tuned values inside the helpers

- `hue_band`: tolerance **14°**, saturation floor **0.50**,
  value floor **0.40**; a reference with saturation **< 0.2** is
  skipped (no hue to match). The speckle pass's loose mask
  re-runs the band at **0.25 / 0.25**. [unrecovered.]
- `plate_mask`: loose mask **tol × 2**; pocket distance
  **tol × 1.25**; pixels within `tight` (12.0) of a reference
  always join. [unrecovered.]
- `_fill_speckle`: specks of at most **3 px** inside the plate
  join it when at least **half** their pixels are still
  plate-ish — a 3×3 closing would erase the thin features
  (outlines, antennae) the rule protects [code]. The case is
  JPEG speckle; the keytest's q80 round trip is its standing
  form [keytest].
- `plate_border_refs`: hue gap **≤ 36°**, saturation **≥ 0.40**,
  value **≥ 0.28**, and the plate must cover **≥ 16** samples
  and **≥ 5%** of the border — "A real plate covers the margin.
  A handful of red roof pixels must not count" [code].
