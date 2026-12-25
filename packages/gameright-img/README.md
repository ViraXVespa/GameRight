# gameright-img

The img toolset of [GameRight](../../README.md) **and** the imglib
image library, folded into one distribution (GameRight
reorganization, steps 4+6): the surface and the library it runs on
ship together, associated with no defined separation — but the
dependency direction stays one-way. It stands on
[gameright-core](../gameright-core) and registers its commands
through core's federated `gameright.commands` entry point, exactly
as a third-party toolset would; installing only gameright-core
yields a working CLI without this group.

- `gameright.img.img` — the thin command surface: `gameright img
  key` (key one chroma plate to alpha), `img remap` (repaint a
  plate to exact #FF00FF), `img matte` (alpha facts + the
  plate-bleed halo check), `img compare` (pixel diff with the
  library's metrics), `img info` (describe an image). The surface
  is stdlib-only at module level and reaches the library lazily,
  per command, failing in plain words when the library or a dep is
  missing — never a traceback.
- `imglib` — the library itself, a top-level import package in this
  same distribution, its import name unchanged:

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

  The library imports nothing from the surface, the registry, or
  the rest of the repo — only numpy / PIL / cv2 and itself. The
  shot group's stdlib PNG codec is a separate stack by design and
  does not touch the library.

## Install and dependencies

```
pip install packages/gameright-img        # from the GameRight repo
pip install -e packages/gameright-img     # editable, for development
```

Dependencies are declared in `pyproject.toml`: gameright-core (the
surface's foundation) plus the library's whole dependency profile —
**Pillow >= 10, numpy >= 1.24, and OpenCV (`opencv-python-headless`
>= 4.8)**. OpenCV is a hard requirement for the library — importing
imglib without it stops with the install command, so no caller
silently takes a slower or different path. Nothing else is
imported: no torch, no game code.

## Tests

```
pip install -e packages/gameright-img     # or PYTHONPATH=packages/gameright-img/src (plus gameright-core's src for the surface tests)
python3 -m unittest discover -s packages/gameright-img/tests
```

- `test_img_*.py` — the surface: the missing-deps failure path
  (plain-words FAILs), missing inputs, CLI dispatch, and the
  golden-backed run of every command against the real keyer.
- `test_selftest.py` — the library's own synthetic self-test, all checks.
- `test_keytest.py` — the golden-set keying regression (below).
- `test_overlay.py` — overlay drawing with the bundled glyph table.
- `test_standalone.py` — subprocess proof that the library imports
  and works with only this package on `sys.path`, from an unrelated
  directory — and that importing it pulls in neither the surface
  nor the registry.

The deps-backed tests skip cleanly where the dependencies are not
installed, so the repo's stdlib-only suites stay green without them.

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
changes, and review the diff when you do. The constants the keytest
stands behind are recorded in the derivation records
([matte](../../design/img-keyer-constants.md),
[key helpers](../../design/img-keyer-plate-constants.md)).

## Provenance and licence

The library was extracted from the WhatDwellsBelow demo's
`tools/lib/imglib` (the frozen WhatDwellsBelow-demo repo) — same
author and owner (Vira X. Vespa), Apache-2.0 licence, same as this repo.
The demo keeps its vendored copy, untouched; this is the copy that
moves. Extraction followed the tools audit's decision 12 (imglib and
the contract kit are extracted during the tools rebuild; imglib
first — pure, tested, zero game coupling). It lived as the
standalone `packages/imglib` dist until the reorganization folded
it into this distribution (steps 4+6): one dist carries the library
and the CLI surface built over it, the `imglib` import name kept.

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
