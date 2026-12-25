## The state GameRight keeps in your repo — the whole list

| Path | Read by | Created by | When absent |
| --- | --- | --- | --- |
| `changelog/unreleased/*.md` | `doc changelog` | you, one entry per change | no pending entries; `next` reports none |
| `CHANGELOG.md` | `doc changelog` | yours already; `assemble` adds sections | derivation needs a recognized version heading (`## M.m.p`, `## vM.m.p`, `## [M.m.p]`) or a `v*` tag |
| `changelog/README.md` | you and your agents — the scheme's local record | you, at step 3 | nothing breaks; the scheme lives only in GameRight's docs |
| `design/routes.yaml` | `look route`, `look context`, `prove load-graph`, `prove smoke --door/--job`; its `code_roots` by `doc code-map check`, `prove script-cap`, the lint group | you | the readers report `INFO`; no `code_roots` means the default roots (`scripts/`, `tools/data/`) |
| `design/*.md` | `look context`, `prove load-graph` | you | — |
| `design/code-map.md` | `doc code-map`, `look context` | you (first table); `code-map patch` maintains it | `code-map check` **fails** |
| `design/tunables*.md` | `doc tunable` | you | no rows to read |
| `design/tasks/*.md` | `doc task` | `doc task new` (folder, file, and index) | `task list` reports `INFO` |
| `tools/data/shot-flows/*.json` | `shot flow`, `shot flows`, `shot gaps` | you | the survey reports `INFO` |
| `tools/data/shot-flows/states.json` | `shot gaps` | you | `gaps` reports `INFO` |
| `tools/data/bakes.json` | `shot bake-check` | you | `bake-check` reports `INFO`, naming the file |
| `tools/data/scenes.json` | `shot capture` | you | any scene name accepted, passed to the driver verbatim |
| `tools/data/movies.json` | `shot movie` | you | `movie --list` reports `INFO` |
| `tools/data/tutorial_shots.json` | `shot tutorial` | you | reports `INFO` |
| `tools/data/text-size.json` | `shot textsize` | you; measurement runs come from the game | reports `INFO` |
| `tools/data/sfx-cues.json` | `media sfx` | you | `media sfx` **fails**, naming the file |
| `tools/data/dupes_allow.json` | `prove dupes --gate` | you, as exceptions are kept | read as empty |
| `tools/data/do_not_merge.json` | `prove extract` | you, as pairs are ruled separate | read as empty |
| `tools/data/unused_hold.json` | `prove unused` | you, as holds are kept | read as empty |
| `_logs/` | `look summary`, `doc prune` | the commands (shot and gate run logs, `lint move` reports, truncated-output detail files) | the readers report `INFO` |
| `SETUP_NOTES.md` | you and your agents | you, during setup | the setup's decisions live only in the session that made them |
| `generated/` | `prove catalogs` | only if you vendor GameRight's generated surfaces into your tree | the check does not apply — not required |

Not state: your project's `.godot/` cache and `.uid` files
are Godot's, written when the gates or shot runs launch it.
