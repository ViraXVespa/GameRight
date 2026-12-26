# `imglib.matte` — named constants

Status: record
Read when: img-keyer-constants: imglib matte named constants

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
