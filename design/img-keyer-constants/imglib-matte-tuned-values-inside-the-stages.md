# `imglib.matte` — tuned values inside the stages

Status: record
Read when: img-keyer-constants: imglib matte tuned values inside the stages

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
