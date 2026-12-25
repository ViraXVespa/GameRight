## The ship group: `gameright ship <mips|export|check|postexport|notes|about>`

The demo's `release.py` — web export and Pages — rebuilt as
registry commands, minus the week ritual (week-start / week-pin /
ci-archive stay with the game repos) and minus archives (they stay
with the demo repo). Everything is stdlib-only. Commands take
`--root <tree>` and point at a game repo:

```
gameright ship export --root ~/path/to/game-repo
```

- `mips` — enable `mipmaps/generate` on texture imports under
  the tree's declared `mip_dirs`, or — undeclared — the default
  folders `assets/sprites`, `assets/tiles`, `assets/props`,
  `assets/fx` (imports outside the folders in force are
  untouched); the output names the folders in force and whether
  they are the tree's declaration or the defaults. `--check`
  reports only and FAILs while any import is waiting on the flip.
  Target-agnostic: it prepares texture imports either way.
- `export` — the export for the tree's declared target.
  - *pages*: the Web export pipeline: mips flip, Godot import,
    `--export-release` (or the Web Debug preset with `--debug --out`),
    then the postexport stamp. The flip and the strip run in a
    scratch copy of the tree, so a failed, interrupted or
    hard-killed export leaves the tree byte-unchanged. No Godot
    binary, no presets, or no project degrades to a plain-words
    INFO.
  - *pages with a declared `source`*: the content assembly. The
    source folder is copied file for file into the publish folder
    (`--out`, default `_out/web` — same-named files overwritten,
    nothing there deleted) and stamped with a `build_id.txt` whose
    id is the hash of the assembled content, plus a `.nojekyll`.
    No Godot steps run and the source is never written to. A
    declared source that is missing, empty, or has no `index.html`
    at its top FAILs before anything is written — the tree
    declared this site, so its absence is a defect, not a
    degrade. `--debug` and `--preset` are Godot-build modes and
    are refused in plain words on a content tree.
  - *itch*: headless import, then `--export-release` of the
    configured preset to the preset's own `export_path`. Before
    anything runs, the export refuses in plain words when the
    export templates for the Godot binary's version are not
    installed (they are a separate download from the editor) or
    the version has no readable source. Afterwards it verifies
    the promised artifacts — the exported file, and its `.pck`
    beside it when the preset does not embed it — exist with
    sane sizes, stamps the export folder with a `version.json`
    (version, channel, preset, platform), and with `--zip` packs
    the folder's contents as `<Project>-<version>-<channel>.zip`
    beside it: the unit an itch upload takes. The version comes
    from the tree's own changelog scheme: the root `version.json`
    once a release has stamped it (a `version` other than the
    `0.0.0` placeholder), else the derived next version — the
    same derivation `gameright doc changelog next` reports.
    The tree itself is never patched; the build contains
    exactly the tree's content.
- `check` — the readiness gate for the declared target: config
  present and valid, the named preset exists in
  `export_presets.cfg` (and, for itch, promises an export path),
  the Godot binary is findable, the export templates for its
  version are installed, the version source is readable, and —
  for a pages tree that declares `music` — every declared music
  file is present in the tree.
  For a declared content site the gate proves the declaration
  instead: the config reads clean, and the source folder is
  there, holds files, and carries an `index.html` — no Godot
  input is consulted. Every problem is listed in plain words;
  FAIL when the tree is incomplete, PASS when it is genuinely
  ready to export. This is the gate a new game runs after
  configuring (below).
- `postexport <dir>` — stamp a Web export: build id from the binary
  (sha256 of index.pck/.wasm/.js), cache-busted shell URLs, the
  service-worker cache renamed to the build id, the notes script
  ensured, and the streamed music copied in — the music the tree
  declares (`music:` in the ship section), or the files `--music`
  names for this run. Declared music that is missing from the
  tree is a FAIL, not a silent ship; a tree that declares no
  music stamps without it, and the stamp's output says no music
  was copied and how to declare it. `--notes-only` only ensures
  the notes script (the Pages cache-reuse path). **Pages target
  only:** on an itch-target tree it refuses in plain words naming
  the target — Web stamping never lands on a platform build.
- `notes` — copy `scripts/data/version.json` and `changelog.json`
  onto a site as loose `data/` files plus a `data/notes.js` payload.
  **Pages target only**, refused on an itch tree the same way.

## Export input hash: `gameright ship pages-hash`

Restored from the demo's `release pages-hash`. It prints one stable
hash of the files that affect the export, so a Pages build can skip a
full Godot export when the hash has not moved. The inputs are
declared in `design/pages-hash.toml` as `files`, `dirs` and `skip`;
with no declaration they are `project.godot`, `export_presets.cfg` and
every file under the tree's code roots. `--out FILE` writes the hash to
a stamp file. A tree with no `project.godot`, a declaration that cannot
be read, or no input files says so plainly and hashes nothing.
