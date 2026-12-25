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
