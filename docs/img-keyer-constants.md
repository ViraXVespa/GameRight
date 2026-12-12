# The keyer's tuned constants — derivation record

Part of [GameRight](../README.md). The derivation record for the
tuned constants of the chroma-plate keyer — `imglib.matte` here,
`imglib.key`'s plate helpers in
[the companion record](img-keyer-plate-constants.md) — filed under
issue #305 (audit finding F-092: no record beyond inline comments).

**Provenance, once for the whole record.** Every value arrived with
the imglib extraction from the WhatDwellsBelow demo
(`tools/lib/imglib`), byte-identical to the extraction commit, and
none has been re-tuned since. The demo's surviving history is
archive-squashed, so the original tuning sessions are **not
recoverable** from either repo's git. Each entry rests on:
**[code]** stated in the code/comments; **[keytest]** pinned by
the golden keytest (below); **[unrecovered]** the historical case
is lost — controls and failure modes are derived from the
algorithm and the history is labelled, not reconstructed.

**The standing oracle.** `tests/test_keytest.py` (gameright-img)
re-keys four golden subjects — `nail`, `tree`, `crack`, `wisp`:
thin metal, foliage, thin dark lines, a soft-rimmed glow — from a
hard synthetic plate (magenta drifting B 153..243, luma gradient,
noise, JPEG q80) and checks eight metrics (sad / area / edge /
halo / inner_mad / inner_detail / real / repeat) against the
demo's limits in `tests/golden/keytest_expect.json`, unchanged.
The truths are the keyer's own pinned output, not ground truth
(F-091): the keytest detects *drift* from the tuned behaviour.

## `imglib.matte` — named constants

- **PLATE_HUE = (275.0, 350.0)**° — the hue window `plate_colour`
  accepts as plate when clustering the border. Set by the
  generator's drift: "Imagine's magenta drifts from violet to
  pink" [code]. Too narrow and a drifted plate reads as no plate
  (picture returned unkeyed); too wide and border paint sharing
  the hue joins the cluster — the 4×-median keep below exists
  because this window alone cannot exclude it.
- **NOISE_K = 3.0** — plate = within this many σ of the local
  plate B(x). The keyer's central tolerance, reused by the trimap
  seeds (at 4× and 2×) and the alpha floor. [code for the role;
  3.0 itself unrecovered — the conventional 3σ choice.]
- **MIN_T = 8.0** (YCrCb) — floor under the plate threshold
  `t = max(MIN_T, NOISE_K·σ)`. Without it, a clean plate (σ≈0)
  sets a threshold so tight that JPEG noise reads as paint.
  [unrecovered value.]
- **TINT = 0.15** — a pixel is *plate-tinted* when its magenta
  excess (min(R,B)−G) reaches this share of the local plate's.
  Tinted regions (glow, veil, shadowed pocket) become
  trimap-unknown, so the solve decides them, not a threshold.
  [code role; value unrecovered.]
- **RING_K = 2.0** — σ multiplier for the alpha solve within 3 px
  of solid paint, outside tinted regions: "JPEG ringing beside
  hard paint is well above the flat plate's noise: twice the
  floor there (not in glows)" [code]. Standing case: the
  keytest's JPEG q80 round trip [keytest]; the `halo` limit is
  the tripwire if it is lowered.
- **POCKET = 4e-3** — a shadowed-plate patch at most this share
  of the picture is plate; larger is paint. The named case is
  the armpit [code]. It caps `key()`'s small-patch rule (64 px
  floor below), so a large pink *painted* region holding
  shadowed-plate colours is not swallowed.
- **DEEP = 6** — pixels farther than DEEP × band from the plate
  are paint even when tinted: "pink or violet robes stay" [code].
  TINT's counterweight: tint says *maybe plate*, depth says *too
  far inside*. Lower it and robe interiors enter the solve;
  raise it and real pockets deep between limbs stay paint.

## `imglib.matte` — tuned values inside the stages

Plate estimation (`plate_colour`, `clean_plate`, `background`):

- Border ring **6 px**; HSV gates **S ≥ 110, V ≥ 90** for a
  border pixel to vote; a cluster needs **max(16, 5% of the
  border)** votes or there is no plate. (The roof case in
  `key.plate_border_refs` is the same failure on the other path.)
  Cluster keep: distance ≤ **max(6.0, 4× median)** — "drop border
  paint that only shares the hue" [code]; reported spread is the
  **95th percentile** of kept distances. A caller-pinned plate
  gets **spread = 2.0** outright: the pin asserts the colour, and
  `background` measures σ for itself from there. [unrecovered.]
- `background`: **two rounds** (global plate seeds B(x), then the
  flood follows the local plate); initial threshold
  **max(MIN_T, 1.5 × spread)**; enclosed pockets join at **≥ 6
  px**; σ = **68th percentile** (≈1σ) of residuals over the inner
  plate (flood eroded by **7×7**), falling back to `t / NOISE_K`
  under **64** samples. [unrecovered.]
- `clean_plate`: inpaint at downscale **min-dim // 256**, radius
  **5**, blur **σ 3.0** — "plates are smooth" [code]; this is
  what lets B(x) follow a drifting plate (the keytest's B
  153..243 recipe is the standing case [keytest]).
- `_plate_dist`: luma at **half weight** (0.25 squared) — "dark
  maroon paint is not plate" [code]; chroma decides.

Trimap and solve (`key`, `solve_alpha`, `colour_field`):

- Default band **max(3, min-dim // 120)** px; already-clear
  pixels (alpha **< 8**) seed the plate side. [unrecovered.]
- Tinted seeds at **4.0 × NOISE_K σ** (components touching the
  plate); the deep-pocket pass re-seeds at **2.0 × NOISE_K σ**;
  a patch counts as shadowed plate at excess **≥ 0.5×** the
  plate's. The 4/2 split is the armpit geometry: a pocket's seed
  must sit nearer the plate than a glow's fringe. [unrecovered;
  cases from comments.]
- Tinted paint refs require plate distance **> 12 × max(σ, 1)**:
  "a thin bright line has no inside" [code]; `crack` and `nail`
  are the standing thin cases [keytest].
- `colour_field` carries paint colour outward at Gaussian scales
  **(1.5, 4, 12, 36)**: near the rim the paint right behind
  dominates, further out the wider art colour [code].
- Alpha floor: **NOISE_K·σ·1.6 / √|F−B|**, clipped to **0.3**.
  The 1.6 is a unit conversion stated in the code — "YCrCb
  chroma units are ~0.6 of RGB" (1/0.6 ≈ 1.67) [code]. Below
  the floor, alpha is the plate's own noise and goes to 0; the
  clip keeps a short B→F vector from flooring a real edge away.
- Faint-pixel lean **1 − alpha/0.25**: below alpha 0.25 the
  unmixed colour is mostly amplified noise, so the carried paint
  takes over linearly [code].
- Despill reaches **band + 2** px — the mixed band where plate
  colour can hide. [unrecovered.]
- `edge_frame`: crop seams cleared at depth **3** by a **5×5**
  opening — "art that really reaches the border is thick there
  and survives a 5 px opening" [code]; seam and counter-case
  both stated in the code.

## How to re-tune

One constant at a time; run the keytest
(`python3 -m unittest discover -s packages/gameright-img/tests`,
deps-complete) and read which metric moved — the metrics record
what each constant protects. If a truth matte must move,
regenerate the goldens only through
`tests/golden/generate_golden.py` — the tool's own generation
path, as the demo made its truths — never by hand, and update
this record with the new value's case in the same PR.
