# packages/

Standalone packages extracted from the tools (CONVENTIONS.md:
"universal gets extracted"). One directory per package; each is
self-contained — its own `pyproject.toml`, README, and tests — and
importable without the `gameright` CLI or the rest of this repo.

- `gameright-godot/` — the Godot toolset: the look group's Godot
  third (`look scenes` / `facade` / `scripts`), the prove group's
  Godot half (`prove script-cap`, the runtime gates `gd-load` /
  `import` / `smoke` / `warnscan` / `build`, and the godot-qa
  bridges `dupes` / `unused`), the lint group's GDScript
  hygiene writers, and the whole ship group (`ship mips` /
  `export` / `check` / `postexport` / `notes` — the release
  surface: exports of the tree's declared ship target, its
  readiness proof, and the Pages publishing stamps),
  registered through the same entry point — with
  the godot-qa hygiene kit folded into the same distribution: the
  dupes and unused checkers ride beside the toolset as the
  top-level `godot_qa` import package (stdlib-only, behind a
  checker registry the rest of the hygiene suite slots into),
  reached lazily by the prove bridges and importing nothing back.
  The Godot toolset to split out (step 5), combined with the
  kit's fold.
- `gameright-godot-shot/` — the Godot shot toolset: the shot group
  (`shot capture` / `flow` / `flows` / `diff` / `crop` / `zoom` /
  `inspect` / `gaps` / `bake-check` / `ocr` / `textsize` /
  `movie` / `fullmap` / `review` / `show` / `tutorial`),
  decomposed from the root distribution's shot monolith into
  protocol / driver / flows / record / images modules, registered
  through the same entry point — with the group's own stdlib PNG
  codec (`gameright.godot_shot.pngimg`) and image operations
  riding inside the same distribution: the shot group stands on
  its own minimal PNG machinery, never on imglib, by design. The
  shot toolset to split out (step 5). Its README records the
  `--gameright-shot-*` protocol flag rename, the trade it made,
  and the retest it owed the new game repo — discharged by
  that repo's shot-protocol implementation (WhatDwellsBelow
  PR #74, merged 2026-12-08).
- `gameright-core/` — GameRight core: the define-once federated
  command registry, the tool contract kit, CLI/MCP/catalog
  generation, the CLI framework (this package ships the `gameright`
  / `gr` commands), the external-deps machinery, and the changelog
  mechanics. Core also serves eight groups directly: the whole
  setup group (`setup about` / `ci` / `starter`), the whole
  flow group (`flow about` / `check` / `steps`), the whole
  watch group (`watch register` / `serve`), the whole
  sweep group (`sweep surface`), the whole slice group
  (`slice about` / `open` / `start` / `plan` / `adjust` /
  `expand`), the status
  group's coordinator half (`status about` / `packet`), and its
  own entries in the prove group (`prove deps`) and the doc group
  (`doc changelog` / `doc mcp`). The foundation every toolset
  stands on; toolsets plug into its registry through the
  `gameright.commands` entry point, and the GameRight
  reorganization's later steps extract the built-in toolsets
  beside it.
- `gameright-doc/` — the doc toolset: the document-writing commands
  (`doc patch` / `task` / `tunable` / `code-map` / `roadmap` /
  `new` / `prune`) and
  their shared BOM/EOL-preserving text-I/O module, registered
  through the same entry point. The first built-in toolset to split
  out (step 4); `doc changelog` is not here — the changelog
  mechanics are gameright-core's.
- `gameright-media/` — the media toolset: the ffmpeg clip edits
  (`media clip`, with its compose/promo/track layers) and the
  placeholder SFX synth (`media sfx`), registered through the same
  entry point. The second built-in toolset to split out (step 4);
  the gameright-godot-shot package reaches its clip module lazily
  for movie encodes.
- `gameright-look/` — the look toolset's generic half: the
  engine-free find commands (`look xref` / `func` / `route` /
  `stat` / `changed`), `look context`, and the definition of `look
  summary` (whose handler is core's session module), registered
  through the same entry point. The third built-in toolset to split
  out (step 4) — and the first to split a single module: the look
  group's Godot third (`look scenes` / `facade` / `scripts`) ships
  in `gameright-godot` (step 5).
- `gameright-prove/` — the prove toolset's generic half: the
  engine-free static checks (`prove contracts` / `catalogs` /
  `load-graph` / `docs-size` / `selftests` / `file-cap`), the
  diff-driven `prove` umbrella, and the status group's Refactorer
  half (`status bot-status` / `cluster-report` — the tree's own
  worklist and the checker for its reports; the status group's
  coordinator half ships in `gameright-core`), registered through
  the same entry point. The fourth built-in toolset to split out
  (step 4) — the second to split a single module: the prove
  group's Godot half (`prove script-cap`, the runtime gates, the
  godot-qa bridges) ships in `gameright-godot` (step 5), and the
  umbrella reaches it through an optional import of the Godot
  toolset.
- `gameright-img/` — the img toolset (`img key` / `remap` /
  `matte` / `compare` / `info`) with the imglib image library
  folded into the same distribution: the surface registers through
  the same entry point, and the library rides beside it as the
  top-level `imglib` import package (keying, geometry, colour,
  comparison, inspection — the repo's first extraction, formerly
  the standalone `packages/imglib` dist), reached lazily by the
  surface and importing nothing back. The fifth built-in toolset
  to split out (step 4), combined with the library's fold (step 6).

- `gameright-signal/` — the signal toolset: the excludable
  movement-signaling module (its commands: `signal setup` /
  `signal serve` / `signal publish` / `signal tail` /
  `signal census` / `signal metrics` / `signal handover` /
  `signal token` / `signal about`), registered through the same
  entry point. The domain system a new setup stands up, and
  the append-only event journal (SQLite, the settled store of
  that prior generation, standing for uncut deployments) with
  the §3.6 envelope, the GitHub and GPU
  queue adapters of record, the router, the reconciler with
  its lost-waits census, the shipped setup surface, and the
  efficiency instrumentation — the module the signaling build
  (#951) ships as GameRight's opening component. Core never
  imports it: an install without this distribution has no
  signal group, which is its excludability.

Future extractions land here the same way. A package here may later
graduate to its own repo, at which point this repo consumes it like
any other user.
