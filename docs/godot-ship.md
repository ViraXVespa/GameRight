# The ship group — carried by the `gameright-godot` distribution

Part of [GameRight](../README.md). The ship group ships in the
`gameright-godot` distribution, registered through the same
`gameright.commands` entry point as every toolset. It was the
last group to leave the root distribution (issue #98 retired
the `wdbtools` package it lived in): every ship command works
on a Godot tree, so the group belongs with the Godot toolset.
It is Godot-specific tooling: release exports for the tree's
declared target, and the Pages post-export stamping — plus,
since issue #154, the assembly of a declared *content site*
for pages trees whose Pages site is static content (docs, a
showroom, a project page) rather than a game build.

## Targets: the tree declares where it ships

A game declares its release target once, in the `ship` section
of its `design/routes.yaml` — the file that already declares
the tree's layout to the tools:

```yaml
ship:
  target: itch              # pages | itch
  preset: "Windows Desktop" # the export preset the target builds
  channel: windows          # itch only: the channel / platform label
```

- **`pages`** — the demo-era flow: a Godot Web export plus its
  Pages stamping. A tree that declares nothing is a pages tree
  (preset `Web`), byte-for-byte the behaviour the group has
  always had.
- **`itch`** — platform builds for itch.io: the configured
  preset is exported, its promised artifacts verified, the
  build stamped with its version, and with `--zip` the export
  folder's contents are packed as the upload unit. Modeled on
  the WhatDwellsBelow repo's hand-rolled pipeline
  (`protocol/itch-ship-pipeline.md` there), which is the
  requirements this path was built against.
- **`source` (pages only)** — a content site instead of a Web
  build: the named folder holds a static site (an `index.html`
  at its top), and the export assembles it into the publish
  folder as it stands. The declaration replaces the preset —
  declaring both is refused — and it is the whole switch: a
  site folder merely sitting in an undeclared tree changes
  nothing, and a tree with neither a Godot project nor a
  declaration keeps the plain-words INFO it has always had.

```yaml
ship:
  target: pages
  source: site              # the folder holding the site
```

- **`music` (pages only)** — the streamed music the postexport
  stamp copies next to a Web export: the files the browser
  streams itself, kept out of the `.pck` by the export preset.
  There is no built-in list — a tree that declares no music
  stamps with no streamed music and the stamp says so, and
  `--music` on `postexport` overrides the declaration for one
  run. A tree that declares music it does not carry FAILs the
  stamp (and `ship check` names the missing files first): the
  tree declared that music, so its absence is a defect, not a
  degrade. The demo-era trees declare the two files they have
  always shipped:

  ```yaml
  ship:
    target: pages
    music:
      - assets/audio/music_dungeon.mp3
      - assets/audio/music_hub.wav
  ```

- **`mip_dirs`** — the folders whose texture imports `ship mips`
  flips (and the export step flips before exporting). A
  declaration replaces the default folders wholesale. The
  defaults are stated, not silent: `assets/sprites`,
  `assets/tiles`, `assets/props`, `assets/fx` — the conventional
  Godot texture homes — and the command names the folders in
  force, and where they came from, in its output.

  ```yaml
  ship:
    mip_dirs: [assets/textures, assets/world]
  ```

An unknown target, an unknown key, an itch declaration with
no preset or no channel, a source that is not a folder inside
the tree, a source declared for the itch target, a source
and a preset declared together, or a `music` / `mip_dirs`
value that is not a list of paths inside the tree is refused
in plain words before anything runs — the declaration is the
one input every ship verdict stands on, so a broken one is
reported, never silently defaulted past.

**The upload is not a command.** The itch path ends at the
verified, zipped upload unit plus a printed release-time
summary (the file, the channel, the platform box to tick, the
page step). The upload itself is browser work at release time,
deliberately: no tooling holds the itch account — no butler,
no API keys, no credentials anywhere in this group.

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
    then the postexport stamp. The `.import` files the flip changed
    and the stripped godot_ai autoload line are restored afterwards,
    exactly as the demo's export-web restores them. No Godot binary,
    no presets, or no project degrades to a plain-words INFO.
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

## Adopting ship in a new game

From a fresh Godot project to a verified upload unit, using
only the commands above:

1. **Give the project an export preset** in the Godot editor
   (Project → Export) for each platform you ship — say a
   `Windows Desktop` preset whose export path lands in a
   build folder (`build/<game>-windows/Game.exe` is the shape
   WhatDwellsBelow uses). Note the preset's `embed_pck`
   choice: a separate `.pck` is verified beside the binary;
   an embedded one needs no sidecar.
2. **Install the export templates** for your Godot version —
   the editor's Export Templates Manager, or the release's
   templates `.tpz` unpacked into the per-user templates
   folder (`~/.local/share/godot/export_templates/<version>/`
   on Linux). `ship check` names the folder it looked in when
   they are missing.
3. **Declare the target** in `design/routes.yaml`:

   ```yaml
   ship:
     target: itch
     preset: "Windows Desktop"
     channel: windows
   ```

   (A Pages game declares nothing at all — or `target: pages`
   with its Web preset's name when it differs from `Web`, plus
   a `music:` list naming the streamed music files the stamp
   copies in, when the game streams music.)
4. **Keep a version source**: the changelog scheme
   (`CHANGELOG.md` plus one entry file per change in
   `changelog/unreleased/` — see the changelog docs) with a
   root `version.json` (`{"version": "0.0.0"}` until the first
   release stamps it), which is all the itch stamp reads.
5. **Prove the tree is ready**:

   ```
   gameright ship check --root .
   ```

   Fix what it lists until it PASSes — that list is the whole
   configuration contract.
6. **Build the upload unit**:

   ```
   gameright ship export --root . --zip
   ```
7. **At release time**, follow the printed summary: sign in to
   itch.io in the browser, open the project, Uploads → Upload
   new file, choose the zip, tick the platform box it names,
   and save. Then verify from the page (signed out) that the
   file downloads, unzips, and starts — a download that has
   not been run is not a verified ship.

## Shipping a content site instead of a game

A tree whose Pages site is static content — documentation, a
showroom, a project page — declares the folder and skips every
Godot step above:

1. **Put the site in a folder** with an `index.html` at its
   top, generated or written however the tree already does it
   (this repo's own showcase is generated by `tools/showcase.py`
   into `site/`). How the content is produced is the tree's own
   business; ship assembles what is there.
2. **Declare it** in `design/routes.yaml`:

   ```yaml
   ship:
     target: pages
     source: site
   ```

3. **Prove and assemble**:

   ```
   gameright ship check --root .
   gameright ship export --root .          # into _out/web
   ```

4. **Publish the folder** the way the tree publishes Pages —
   this repo keeps its manual GitHub Actions workflow, which
   uploads `site/` itself; a tree that publishes the assembled
   folder instead points its workflow at `_out/web`. Ship
   assembles; publishing stays the tree's route, exactly as
   the itch upload stays browser work.

Not ported: the published code graphs (`game.html` / `tools.html`
and their data bundles). Code graphs are game-specific, not
portable tooling (Vira's ruling, 2026-12-07): each game repo owns
its own graph generation — the frozen demo keeps its existing
pipeline, and the new game will build its own when it needs one.
That ruling also settles the graphs' file-level pages
(`game-full.html`, `tools-full.html`) and the tools health bundle:
game-side concerns, not a future batch of this repo.

Validated against the frozen demo: notes publishes the demo's real
label (1.0.0, 8 entries). The itch path is validated on fixture
Godot trees with a stubbed step runner (real exports are not
unit-testable); its shape follows the game repo's pipeline,
which was proven on the real WhatDwellsBelow tree.
