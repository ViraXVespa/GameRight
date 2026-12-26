# gameright-img — the image surface and the imglib library

Part of [GameRight](../README.md). The img group —
`gameright-img` (PyPI) — is the thin command surface over the
`imglib` image library; the library is folded into the same
distribution (its `imglib` import name unchanged), and the
surface reaches it lazily, per command. This page covers the
commands. The library itself — its modules, its golden keying
regression, and its provenance — is documented in the
[package README](../packages/gameright-img/README.md). The keyer's
tuned constants have their own
derivation records ([matte](../design/img-keyer-constants.md),
[key helpers](../design/img-keyer-plate-constants.md)).

## The img group: `gameright img <key|remap|matte|compare|info|about>`

The thin command surface over the imglib library, folded into the
same `packages/gameright-img` distribution — the piece PR #8 deliberately left as a separate decision,
taken when the remaining tools work was completed (2026-12-07). Like
`media`, it fits no phase group (keying a sprite plate is neither
evidence production nor docs nor shipping), so it is a small group of
its own. The library does the work; the commands parse, call, and
report:

- `key SRC [--out PNG] [--band N]` — key one chroma plate to alpha
  with the staged keyer (`imglib.matte`), the one the demo's sprite
  pipeline keyed with. A picture with no plate on its border is
  written unchanged, as INFO.
- `remap SRC [--out PNG] [--wand N] [--tol N] [--edge N] [--mask PNG]`
  — repaint a generated plate to exact #FF00FF
  (`imglib.key.remap_plate`, the demo's `media.py plate-remap`).
- `matte PNG` — inspect a keyed picture: describe facts plus the
  plate-bleed halo check; leftover bleed is a FAIL.
- `compare BEFORE AFTER [--tol N] [--max-ratio R] [--heatmap PNG]` —
  pixel diff with the library's metrics (score, changed share,
  regions). `--max-ratio` is the fail gate. (The shot group's `diff`
  is a different tool: stdlib-PNG game-shot evidence.)
- `info PNG [--colors N]` — describe one image: size, alpha,
  content box, palette (`imglib.look.describe`).

Paths are arguments (no `--root`), the way the demo's plate-remap
took them. The dependency boundary holds: the surface module stays
stdlib-only at import time
and these commands import imglib lazily — an installed package wins,
otherwise this checkout's `packages/gameright-img/src` is used. When the
package or one of its deps (Pillow, numpy, OpenCV — the package's
own, declared in its pyproject) is missing, the command FAILs in plain words
naming what is missing and the install command
(`python3 -m pip install gameright-img`) — never a traceback,
never a silent skip.

```
gameright img key plate.png
gameright img remap generated.png --out plate.png
gameright img matte sprite.keyed.png
gameright img compare before.png after.png --max-ratio 0.02
```

## Golden-set keying check: `gameright img keytest`

Restored from the demo's `media keytest`. Each truth matte in a golden
folder is composited over a hard synthetic plate and keyed again, and
the demo's metrics are judged against an expected-values file. The
golden folder (`--golden DIR`, holding `truth/`, `sources/` and
`keytest_expect.json`) and the expected-values file (`--expect FILE`)
can be named by the caller; by default the golden set beside the img
tests is used. `--only` picks names, and `--make-truth` rewrites the
truths from the current key of the source plates. A missing golden
folder, truth, source plate or expectations file says so plainly and
checks nothing.
