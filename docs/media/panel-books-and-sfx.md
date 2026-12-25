## Panel books and placeholder sound effects

The panel-book package (issue #379) is three faces over one
shared data model: a book is four JSON files keyed by panel id
— a panels manifest, a lettering map, a dwell map and a pages
map — and each face reads and writes the model's files, so the
faces compose in any order. The manifest is the animatic's
strict shape (`{panel_id: image}` or an ordered list), extended
at the model's edge with text-card entries (`{"card": words}`):
the letterer and the composer materialise a card into an image
file and write the strict shape back out, so what reaches
`media animatic` is always the shape it already consumes.

`gameright media letter` is the lettering engine (piece 1): a
panels manifest and a lettering map in, lettered panels and
the manifest that names them out. Each lettering item is
`{text, kind, pos}` in panel pixels, with optional `size`,
`maxw`, `tail` and `fit`: `speech` draws a rounded balloon with
a tail (to the item's `tail` tip, or below the box by default),
`radio` a double-border box in italic, `caption` a plain box,
and `sfx` bare stroked text. Text wraps greedily and the box
sizes to the wrapped text; a `fit: [w, h]` item shrinks its
type until the box fits inside the box given — the shrink-to-fit
a hand letterer applies to a sign or a fixed band, carried in
the data. Fonts are files (`--font`, `--font-italic`), never
fontconfig. Panels the map does not name pass through
unlettered. Refusals are plain words before anything is
written; the lettered panels render into a staging folder and
move into place only when every panel has rendered.

```
gameright media letter panels/manifest.json LETTERING.json --out-dir lettered/
```

`gameright media book` is the panel-book composer (piece 2): a
panels manifest and a pages map in, paginated page images and
a PDF out — and, written into the same folder, the data model
itself (`manifest.json` naming every panel image by absolute
path, `pages.json`, and `dwells.json` when `--dwells` is
given), so the folder is a complete animatic input set. Panels
stack down each page at the page width (`--page-width`,
default 1280) between margins and gutters, each framed with a
black border, the page number centred in the footer; a card
entry renders as a full-width text card. Every panel must
carry a page and the map must name only manifest panels —
both refuse in plain words before anything is written.

```
gameright media book lettered/manifest.json PAGES.json --dwells DWELLS.json --out-dir book/
gameright media animatic book/manifest.json book/dwells.json --pages book/pages.json --out film.mp4
```

`gameright media sfx` renders placeholder SFX wavs from a cue spec
(`tools/data/sfx-cues.json` in the target tree: sine/noise/mix/cat
synth graphs), byte-identical to the demo's output — the rendering
formulas are pinned by sha256 goldens in the tests, and `--check`
against the frozen demo passes all 21 of its cues. `--list`,
`--only`, `--prefix`, and `--dry-run` work the way the demo's did.

```
gameright media sfx --root ~/path/to/game-repo
gameright media sfx --check --root ~/path/to/game-repo
gameright media sfx --list --prefix p9_ --root ~/path/to/game-repo
```
