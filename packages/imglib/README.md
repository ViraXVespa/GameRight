# imglib

Shared image library: chroma-plate keying, geometry, colour, comparison
and image-inspection helpers, as a standalone Python package.

```python
from imglib import imgio, geom, color, key, compare, look
```

| Module | What it does |
|---|---|
| `imgio` | Load/save, the MAGENTA plate constant |
| `geom` | Bbox, crop, fit, scale, flip, grid detection, shrink policies |
| `color` | Colour distance, background refs, palette, contrast |
| `key` | Plate mask, plate remap, key entry points |
| `matte` | The staged chroma-plate keyer (clean plate, trimap, alpha solve, decontaminate) |
| `band` | Edge-band analysis used by the keyer and the interior checks |
| `grid` | Pixel-grid detection and recovery |
| `compare` | Pixel diff, heatmap, score, montage |
| `look` | Describe / layout / contrast / anchors / halo / motion — plain-data reports for a model that cannot see well |
| `overlay` | Post-key pixel-text overlays (5x7 glyphs, bundled in `glyphs`) |
| `glyphs` | The 5x7 pixel glyph table (data) |
| `selftest` | The library's synthetic self-test (`selftest.run()`) |

## Install and dependencies

```
pip install packages/imglib        # from the GameRight repo
pip install -e packages/imglib     # editable, for development
```

Dependencies are declared in `pyproject.toml` and are the package's
whole dependency profile: **Pillow >= 10, numpy >= 1.24, and OpenCV
(`opencv-python-headless` >= 4.8)**. OpenCV is a hard requirement —
importing imglib without it stops with the install command, so no
caller silently takes a slower or different path. Nothing else is
imported: no torch, no game code, no wdbtools.

## Tests

```
pip install -e packages/imglib     # or PYTHONPATH=packages/imglib/src
python3 -m unittest discover -s packages/imglib/tests
```

- `test_selftest.py` — the library's own synthetic self-test, all checks.
- `test_keytest.py` — the golden-set keying regression (below).
- `test_overlay.py` — overlay drawing with the bundled glyph table.
- `test_standalone.py` — subprocess proof that the package imports and
  works with only itself on `sys.path`, from an unrelated directory.

The tests skip cleanly where the dependencies are not installed, so
this repo's own (stdlib-only) suite stays green without them.

### The golden set

`tests/golden/` ports the demo's keytest. Each golden is a synthetic
source plate (a subject painted on clean magenta) with a pinned truth
matte made by keying that plate once — the demo made its truths the
same way. The test re-keys each truth from a hard synthetic plate
(drifting magenta, noise, JPEG q80) and checks sad / area / edge /
halo / inner_mad / inner_detail / real / repeat against the demo's
limits in `golden/keytest_expect.json`. The subjects are synthetic
(the demo's are game art) and keep its hard cases: thin metal,
foliage, thin dark lines, a soft-rimmed glow. Regenerate the set with
`tests/golden/generate_golden.py` — only for intentional keyer
changes, and review the diff when you do.

## Provenance and licence

Extracted from the WhatDwellsBelow demo's `tools/lib/imglib` (the
frozen WhatDwellsBelow-demo repo) — same author and owner (Vira
X. Vespa), MIT licence, same as this repo. The demo keeps its vendored
copy, untouched; this package is the copy that moves. Extraction
followed the tools audit's decision 12 (imglib and the contract kit
are extracted during the tools rebuild; imglib first — pure, tested,
zero game coupling).

What the extraction changed, deliberately:

- `overlay` no longer reaches back into a tools tree for its font.
  The 5x7 glyph table is bundled as `imglib.glyphs` (the data,
  extracted from the demo's `gen_prompt_glyphs.py`).
- Install hints in error messages point at this package's own
  dependencies instead of the demo's `tools/requirements.txt`.
- The golden keytest's subjects and output scale are the standalone
  set described above; its plate recipe, metrics and limits are the
  demo's, unchanged.

What did **not** come across:

- `scunet.py` — the SCUNet denoiser wrapper stayed behind. It is not
  part of the pure library: it needs torch + einops, downloads model
  weights at runtime, resolves its cache through the demo's repo
  layout, and its only consumer was the demo media pipeline's
  bible-normalize (DepthDriver's remit in the split). If a consumer
  lands here, it can return as an optional `ml` extra with the cache
  path fixed; the vendored network code itself is Apache-2.0
  (cszn/SCUNet) and is still in the demo for reference.

## Layout

This package establishes the repo's `packages/` layout for extracted
standalone packages (see `packages/README.md`): one directory per
package, each with its own `pyproject.toml`, README and tests,
importable without the `gameright` CLI. Extraction came first, with no
commands over the library; the thin `gameright` surface has since been
built (the `img` group: `gameright img key|remap|matte|compare|info`,
`src/wdbtools/img.py`). It imports this package lazily — an installed
package wins, otherwise the checkout's `packages/imglib/src` — and
fails in plain words when the package or a dep is missing. Nothing in
`src/wdbtools` imports imglib at module level; wdbtools stays
stdlib-only and the deps remain this package's own.
