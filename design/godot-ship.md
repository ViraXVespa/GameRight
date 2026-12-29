# The ship group

Status: current plan
Read when: the ship group's design — the tree's declaration, the targets, and the stamp
Code: `packages/gameright-godot/` (code-map: `gameright-godot`)

The ship group is the Godot toolset's release half: `gameright ship` exports a Godot tree for the target the tree declares, and stamps what it publishes. It ships in the `gameright-godot` distribution — it was the last group to leave the root distribution, because every ship command works on a Godot tree — and it is stdlib-only. Its manual stands at the godot-ship door; this record states its design.

## The tree declares where it ships

One declaration, in the `ship` section of the tree's own `design/routes.yaml` — the file that already declares the tree's layout to the tools — names the target (`pages` or `itch`), the preset, the channel, and the optional legs (a content `source`, the streamed `music`, the `mip_dirs`). Every ship verdict stands on that declaration, so a broken one — an unknown target or key, an itch declaration with no preset or channel, a source and a preset declared together, a path outside the tree — is refused in plain words before anything runs, never silently defaulted past. A tree that declares nothing is a pages tree with the `Web` preset: the undeclared form is the group's standing behaviour, byte-for-byte what it has always done, not a fallback improvised per run.

## The declaration draws the degrade line

What a tree has not declared, the group treats as absent by choice: no Godot binary, no presets, no project on an undeclared tree degrades to a plain-words INFO, and the run writes nothing. What a tree *has* declared, its absence is a defect: declared music missing from the tree fails the stamp (and `ship check` names the files first), a declared content source missing, empty, or carrying no `index.html` at its top fails before anything is written, and an itch export whose templates for the binary's version are not installed refuses before it runs. The same fact is a degrade or a failure depending only on whether the tree declared it — the declaration is what turns a missing input from the tree's business into the group's verdict.

## The export never writes the tree it ships

The pages export flips mipmaps and runs Godot in a scratch copy of the tree, so a failed, interrupted, or hard-killed export leaves the tree byte-unchanged. The content assembly copies its declared source file for file into the publish folder and never writes to the source. The itch export stamps the export folder beside the build; the tree itself is never patched, and the build contains exactly the tree's content. A ship run's writes land only where publishing happens — the publish folder, the export folder, the stamp files — never in the source it read.

## Two publish shapes under one target

The pages target publishes either a Godot Web build (mips flip, import, export, then the postexport stamp) or, where the tree declares a `source`, a static content site assembled as it stands — the declaration replaces the preset, and declaring both is refused. The content form runs no Godot steps at all: a docs tree or a showroom ships through the same door as a game, with the same check standing in front of it (`ship check` proves the declaration instead of the Godot inputs). The itch target publishes a platform build: the configured preset exported to its own export path, the promised artifacts verified to exist with sane sizes, the folder stamped with its version, and with `--zip` the folder's contents packed as the one file an itch upload takes.

## The stamp is derived from the content

The postexport stamp names the published thing by its own content: the build id is the hash of the exported binary (or of the assembled site's content), the shell's URLs are cache-busted to it, and the service-worker's cache is renamed to it — a published build carries its identity in itself, so no reader has to trust a label the build did not earn. The version likewise comes from the tree's own scheme — the root `version.json` once a release has stamped it, else the derived next version, the same derivation `gameright doc changelog next` reports — never a version the group invents. Beside the stamp stands `ship pages-hash`: one stable hash of the files that affect the export, its inputs declared in the tree's `design/pages-hash.toml`, so a Pages build can skip a full export when the hash has not moved.

## The upload is not a command

The group ends at the verified, stamped, zipped upload unit and a printed release-time summary. The upload itself is browser work at release time, deliberately: no tooling in this group holds the itch account — no butler, no API keys, no credentials anywhere in it. What the demo's `release.py` carried that this group does not: the week ritual (week-start, week-pin, ci-archive stay with the game repos) and archives (they stay with the demo repo). The group is the export and the stamp; the release remains the tree's own act.
