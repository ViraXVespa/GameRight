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
