# The ship group — carried by the `gameright` distribution

Part of [GameRight](../README.md). The ship group is the one
built-in toolset that has not been split into its own package:
it ships in the root `gameright` distribution itself,
registered through the same `gameright.commands` entry point
as every toolset. It is Godot-specific tooling: the web export
pipeline and its post-export stamping.

## The ship group: `gameright ship <mips|export|postexport|notes>`

The demo's `release.py` — web export and Pages — rebuilt as
registry commands, minus the week ritual (week-start / week-pin /
ci-archive stay with the game repos) and minus archives (they stay
with the demo repo). Everything is stdlib-only. Commands take
`--root <tree>` and point at a game repo:

```
gameright ship export --root ~/path/to/game-repo
```

- `mips` — enable `mipmaps/generate` on texture imports under
  `assets/sprites|tiles|props|fx` (UI imports untouched); `--check`
  reports only and FAILs while any import is waiting on the flip.
- `export` — the Web export pipeline: mips flip, Godot import,
  `--export-release` (or the Web Debug preset with `--debug --out`),
  then the postexport stamp. The `.import` files the flip changed
  and the stripped godot_ai autoload line are restored afterwards,
  exactly as the demo's export-web restores them. No Godot binary,
  no presets, or no project degrades to a plain-words INFO.
- `postexport <dir>` — stamp an export: build id from the binary
  (sha256 of index.pck/.wasm/.js), cache-busted shell URLs, the
  service-worker cache renamed to the build id, the notes script
  ensured, and the streamed music copied in. Missing streamed music
  is a FAIL, not a silent ship. `--notes-only` only ensures the
  notes script (the Pages cache-reuse path).
- `notes` — copy `scripts/data/version.json` and `changelog.json`
  onto a site as loose `data/` files plus a `data/notes.js` payload.

Not ported: the published code graphs (`game.html` / `tools.html`
and their data bundles). Code graphs are game-specific, not
portable tooling (Vira's ruling, 2026-12-07): each game repo owns
its own graph generation — the frozen demo keeps its existing
pipeline, and the new game will build its own when it needs one.
That ruling also settles the graphs' file-level pages
(`game-full.html`, `tools-full.html`) and the tools health bundle:
game-side concerns, not a future batch of this repo. There is no
itch.io pipeline here — that arrives when the new game produces
builds.

Validated against the frozen demo: notes publishes the demo's real
label (1.0.0, 8 entries).
