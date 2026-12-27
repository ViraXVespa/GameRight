# Clip ops and the compose layer

Status: current plan
Read when: the clip wrapper's design — ops as importable functions, and the recipe layer standing on them

`media clip` is the demo's ffmpeg wrapper rebuilt: `info`, `trim`, `join` (any crossfade transition), `caption` (one caption or timed cues), `sbs`, `export` (X / GIF / portrait, with the X limits checked), `crop`, `zoom`, `fit`, `wipe`, `pip`, and `mark`. Inputs are paths as given; `--root` places the default output folder (`<root>/_logs/clip/`) and the `tools/data/movies.json` that named `--box` regions read.

## Ops are functions first

The ops are importable functions (`join`, `trim`, `info`, …) taking paths and returning the output path, with refusals raised as `ClipError`. The command surface parses, calls, and reports; a build script calls the functions directly instead of shelling out to the CLI. This is the seam the rest of the house stands on: the shot group's movie encode reaches this module's functions lazily, and media's own compose layer is built from the same calls a script would make.

## The compose layer

The recipes sit on top of the primitives in three modules mirroring the demo's own layering: `gameright.media.promo` (the promo styling: chip labels, the eased grip divider, end cards), `gameright.media.track` (portrait subject-tracking fills — `--fill track|focus|box` — and segment joins), and `gameright.media.compose` (the recipes themselves):

- `punch` — ease into a `--box`, hold, ease back out.
- `callout` — a box or ring outline plus a promo chip label, an optional leader line, over a start/end span.
- `montage` — clips joined with a fade, chip titles from `--labels`, an optional end card.
- `ba` — the before/after recipe: it finds what changed, zooms in and slider-wipes a small or subtle change, and goes side by side for a big one; `--layout` forces the choice. `--style promo` (on `ba` and on `wipe`) is the promo comparison: chip labels with subtitles, an eased grip divider, one sweep, and a `.comparison.json` recipe sidecar beside the output — the recipe that made the piece stands recorded next to the piece.
- `spec` — a JSON edit list (punch / callout / caption / hold / lower-third / ba / export steps, or a montage with per-segment titles, trims, joins, and callouts) run in order, paths relative to the spec file. The spec is the declarative form of the same recipes: an edit is data before it is a run.
