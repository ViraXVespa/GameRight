# imglib colour, comparison, and programmatic eyes

Status: current plan
Read when: imglib's measurement half — colour facts, image comparison, and text reports of what an image holds

## Colour

`imglib.color` holds the colour helpers: distance (RGB→Lab, D65, through OpenCV when present), background references, palette, and WCAG contrast. Colour questions are answered in perceptual terms — a Lab distance, a contrast ratio — because the library's callers judge keying residue, palette drift, and text legibility, none of which an RGB difference states honestly.

## Compare

`imglib.compare` compares two images: per-pixel delta (max channel difference), changed regions, a heatmap, a score, and a labeled montage. It is the library's general diff — the `img compare` command's engine, with `--max-ratio` as its fail gate. (The shot group's `diff` is a separate tool over its own codec, for game-shot evidence; the two are not merged, by the shot-images record's boundary.)

## Programmatic eyes

`imglib.look` is the library's answer to a model that cannot see well: compact text facts about an image, plus optional annotated PNGs. Every function returns plain data; the `fmt_*` formatters turn it into short text, and short is a design rule — these reports are read in a session's context, like the look group's packets.

- `describe` — size, alpha coverage, content box, margins, palette.
- `regions` — element boxes (components) with layout checks: off-screen, clipped, overlap, alignment, spacing.
- `contrast` — the WCAG ratio of a box (the most common colour is the background; the colour farthest from it in Lab with a real share is the text) and the safe-area check.
- `grid` / `zoom` — a labeled coordinate overlay; crop + zoom.
- `find` — locate a template or sprite (OpenCV matchTemplate, best first).
- `halo` — colour bleed on the rim of a keyed image, and edge density: the `img matte` check's ground.
- `motion` — changed-pixel share per frame across a sequence.

## Post-key overlays

`imglib.overlay` draws pixel text onto a keyed still after keying and fitting: a manifest row's `overlay` declaration (lines, box as fractions of the canvas, fill, centre on the box or on the cloth) is applied as the last step of the rekey pass, so a rekey can never drop it. The font is the bundled 5×7 glyph table (`imglib.glyphs`, data only) — bundled deliberately at extraction, because the demo version reached back into its tools tree to import the table at draw time; the module stands alone or it does not ship.
