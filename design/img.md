# The img toolset and the imglib library

Status: current plan
Read when: the img group's design — the thin command surface and the library it stands on
Code: `packages/gameright-img/` (code-map: `gameright-img`)

`gameright-img` is the thin command surface over the `imglib` image library; the library is folded into the same distribution, its `imglib` import name unchanged. Like media, the group fits no phase group — keying a sprite plate is neither evidence production nor docs nor shipping — so it is a small group of its own, registered through core's federated entry point like every toolset.

## Core invariants

- **The surface is thin; the library does the work.** The commands parse, call, and report; every behaviour lives in `imglib`. The surface module stays stdlib-only at import time and reaches the library lazily, per command.
- **Dependency direction is one-way.** The library imports nothing from the surface, the registry, or the rest of the repo — only numpy, Pillow, OpenCV, and itself. The surface and the library ship together with no defined separation between them, but the library never reaches back; the standalone suite proves it imports and works with only this package on `sys.path`, from an unrelated directory.
- **The library's deps are hard, and named.** Pillow, numpy, and OpenCV are the library's own, declared in its pyproject. OpenCV is a hard requirement: importing imglib without it stops with the install command, so no caller silently takes a slower or different path. At the surface, a missing package or dep fails the command in plain words naming what is missing and the install command (`python3 -m pip install gameright-img`) — never a traceback, never a silent skip.
- **The keyer's behaviour is pinned, not approximate.** The staged keyer's tuned constants carry their own derivation records ([img-keyer-constants.md](img-keyer-constants.md), [img-keyer-plate-constants.md](img-keyer-plate-constants.md)), and the golden keytest — each truth matte composited over a hard synthetic plate and re-keyed, eight metrics judged against the demo's limits — detects drift from the tuned behaviour. The truths are the keyer's own pinned output, not ground truth: the keytest detects *drift*, and regeneration of the golden set is for intentional keyer changes only, with the diff reviewed.

## The surface

`gameright img <key|remap|matte|compare|info>` takes paths as arguments (no `--root`), the way the demo's plate tools took them: `key` keys one chroma plate to alpha with the staged keyer (a picture with no plate on its border is written unchanged, as INFO); `remap` repaints a generated plate to exact #FF00FF; `matte` inspects a keyed picture — describe facts plus the plate-bleed halo check, leftover bleed a FAIL; `compare` is the pixel diff with the library's metrics, `--max-ratio` its fail gate (the shot group's `diff` is a different tool: stdlib-PNG game-shot evidence); `info` describes one image. `img keytest` runs the golden-set check, its folder and expectations nameable by the caller.

## The library beyond the keyer

The keyer (`imglib.matte`, `imglib.key`) is one part of the library. The rest — geometry and pixel-art sizing, colour and measurement, the programmatic-eyes reports, post-key overlays — stands in two siblings:

## Jobs

| Job | Open |
|---|---|
| Geometry, sizing, and the pixel grid | [img-geometry.md](img-geometry.md) |
| Colour, comparison, and programmatic eyes | [img-measure.md](img-measure.md) |
| The keyer's tuned constants (matte) — record | [img-keyer-constants.md](img-keyer-constants.md) |
| The keyer's tuned constants (plate helpers) — record | [img-keyer-plate-constants.md](img-keyer-plate-constants.md) |
