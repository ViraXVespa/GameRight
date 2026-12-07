# Changelog

Plain semver, this repo's own cadence (see CONVENTIONS.md).

Pending changes are not written here. Each change carries one entry
file in `changelog/unreleased/`, and a release assembles the pending
entries into this file under the new version's heading. The format
and mechanics are documented in `changelog/README.md`; the tooling is
`gameright doc changelog`.

## 0.1.0 — 2026-12-07

- The repo is renamed: WhatDwellsBelow-tools becomes **GameRight** (the
  old name redirects to the new one). The README and conventions are
  reframed to say what the collection is — an organic, need-driven set
  of tools for agentic game development, grown tool by tool as needs
  arose and expected to keep expanding — and to lay out the direction
  now underway: pick-and-choose subpackages split into generic and
  Godot-specific tooling. The split itself, the `gameright-*` package
  names, and the CLI's rename to `gameright` / `gr` are later steps of
  the reorganization; no command, package, or module is renamed in this
  step, and the `wdb` CLI works exactly as before.

  The version line restarts at **0.1.0** under one unified line: the
  repo and its packages (`imglib`, `godot-qa` — already at 0.1.0) share
  a single version from here, no longer tracked separately. This
  release assembles every pending entry into the restart, so the work
  recorded below (the godot-qa kit, the imglib command surface, the
  lint writers, the media compose layer, shot batch 2, the bump policy,
  and the Tesseract dependency declaration) ships as GameRight 0.1.0;
  the 0.2.0 and original 0.1.0 sections further down the changelog are
  the former lineage's record, kept as history.

  The changelog mechanics gain the one adaptation a restart needs,
  declared here rather than worked around silently: an entry may carry
  a `reset: M.m.p` header making its release take exactly that version
  (this entry is the first use), and the derivation base is now the
  newest version heading in CHANGELOG.md — the reviewed, ordered
  record of releases — instead of the largest `v*` tag, which after a
  restart still names the superseded lineage. The release check
  recognizes a restart whose declaring entry was created and consumed
  by the release change itself by its shape — a new top version below
  the base, which no bump can produce — and validates its consistency
  in place of a derivation. Two derivation tests were re-pinned to
  the new rule, and the restart paths are covered by new ones.

- Tesseract OCR is now a declared, required dependency in deps.toml,
  ahead of the `wdb shot ocr` port that needs it. The shot group's
  first batch deferred ocr specifically on the missing Tesseract
  binary; declaring the dep now — with the usual plain-words
  needed-by and how-to-get-it prose — means the port lands on a
  ready, checked dependency instead of another silent skip, the
  same reasoning that made the other deps required rather than
  optional. The tests workflow installs `tesseract-ocr` with the
  other apt deps, so CI's `wdb prove deps` step finds it and passes
  with the new entry. No code invokes tesseract yet: the manifest
  guard only fails on invoked-but-undeclared programs, so a
  declaration ahead of its call site needs no guard change. The
  README's Setup list and the shot group's deferred-batch notes
  (README and the shot module's docstring) now record that the
  dependency is declared and installed and the ocr port is
  unblocked.

- Adds the bump-selection policy to the changelog mechanics doc:
  patch is the default for routine work; a minor bump happens at a
  Grok Build week start, and a major bump at release milestones.

- The godot-qa kit lands as a standalone package (packages/godot-qa):
  the demo lint suite's dupes and unused checkers, extracted with
  their semantics unchanged — duplicate functions, blocks and clones
  with the allow-file gate, and the dead-code reference graph with its
  hold file and apply-ready judgment — behind a small checker registry
  the rest of the hygiene suite slots into later. The package is
  stdlib-only with zero dependencies, carries its own CLI
  (`python -m godot_qa`, or the `godot-qa` console script) and its own
  test suite, and was validated against a clean clone of the frozen
  demo: dupes and unused agree with the demo's own tools exactly,
  counts and rows alike. The writer half of the demo tools (apply,
  docfix, split, move) deliberately did not come across — the kit
  checks, it does not edit.

  On the wdb side, two thin commands surface the kit: `wdb prove
  dupes` and `wdb prove unused`. They import the package lazily, so
  src/wdbtools stays stdlib-only; a checkout without the package
  installed gets a plain-words INFO result naming the install instead
  of a crash, and the package is declared as the optional `godot-qa`
  entry in deps.toml. CI installs the package and runs its suite next
  to imglib's. prove's diff-driven selection is unchanged — the two
  sweeps are heavy, whole-tree checks and stay explicit commands.

- The imglib package now has its thin `wdb` command surface: a new
  `img` group with five commands — `wdb img key` (the staged chroma
  keyer, the one the demo's sprite pipeline keyed with), `wdb img
  remap` (repaint a generated plate to exact #FF00FF, the demo's
  `media.py plate-remap`), `wdb img matte` (a keyed picture's alpha
  facts plus the plate-bleed halo check), `wdb img compare` (pixel
  diff with the library's metrics), and `wdb img info` (describe:
  size, alpha, content box, palette). PR #8 extracted the library
  with no commands over it — "a thin surface is a separate decision";
  this is that decision, taken when the remaining tools work was
  completed. The group is its own, on the media precedent: keying a
  sprite plate fits no phase group. The dependency boundary holds —
  wdbtools stays stdlib-only, the commands import imglib lazily (an
  installed package wins, otherwise this checkout's
  `packages/imglib/src`), and when the package or one of its deps is
  missing the command fails in plain words naming what is missing
  and the install command, never a traceback or a silent skip. The
  golden keytest plate runs through the real CLI in the tests,
  proving the surface reaches the real keyer.

- The lint group is new: `wdb lint split`, `wdb lint move`,
  `wdb lint requal`, and `wdb lint blanks` — the demo `lint.py`
  writer commands, the last unported piece of the demo's lint
  surface. They fit no phase group (prove verifies and never
  mutates; doc writes documents, not code), so they have a group of
  their own, on the media precedent; prove's purpose line no longer
  claims "lint". The demo's read-only lint reports (dupes, unused,
  hostify) stay slated for the later godot-qa kit.

  Demo semantics are ported faithfully — split's facade-plus-helpers
  planner (host-first instance funcs, delegates, cluster-folder
  naming), requal's code/comment/string classification and
  BAD-CALLER scan, move's single-pass reference rewrite with `.uid`
  sidecars and wrappers, blanks' protected strings and fences — with
  the write-order safeguards strengthened: every refusal now happens
  before a byte is written (move's residual scan runs on the
  in-memory post-move tree; split's requal and line-multiset checks
  run in memory), writes are staged with rollback, and a split whose
  result fails the post-write `gd-load` compile check is rolled
  back, where the demo wrote first and reported after. `--dry-run`
  runs the full check pipelines; no-op runs report `changed=0`.
  Move's run report lands in the tree's `_logs/move-cluster/`,
  readable by `wdb look summary move-cluster`. Two respellings
  follow the codemap precedent: move's `--files` is repeatable (one
  file per use) and blanks' paths are a repeatable `--path`.

- The media group's clip compose layer is ported, completing the
  demo media.py surface that stays in the tools repo. `wdb media
  clip` gains five operations on top of the batch-1 primitives:
  `punch` (ease into a box, hold, ease back out), `callout` (box or
  ring outline plus a promo chip label with staggered fades and an
  optional leader line), `montage` (crossfade-joined clips with chip
  titles and an optional end card; per-segment titles, subtitles,
  trims, seam joins and callouts when driven from a spec), `ba` (the
  before/after recipe — it finds what changed, zooms in and
  slider-wipes a small or subtle change, goes side by side for a
  strong wide one, and reports its pick), and `spec` (the JSON edit
  list: punch, callout — static or subject-tracked — hold,
  lower-third, caption, ba and export steps run in order, every path
  relative to the spec file). The promo styling lands with it:
  `wipe --style promo` and `ba --style promo` render the chip-labelled
  comparison with an eased grip divider and one sweep, and write the
  `.comparison.json` recipe sidecar beside the output. The portrait
  subject-tracking fills (`--fill track|focus|box`) now work on
  `fit`, `export`, `montage` and spec exports, cropping each segment
  to its tracked or callout region before chips and cards are drawn,
  so a native portrait export never re-crops its own annotations.

  The layer lives in three new modules mirroring the demo's own
  dependency order — media_promo (chips, cards, the eased promo wipe,
  comparison identity plates), media_track (track keyframes, chip
  placement and collision, segment joins, portrait geometry) and
  media_compose (punch, callout, montage, ba, spec) — over the
  existing media_clip primitives; `zoom` learned the demo's ease-back
  parameter, and the fx layer's change finder (`change_box`, deferred
  with `ba` in batch 1) joins the primitives to serve it. Demo SystemExit/ValueError failures surface as the registry's
  plain-words clip errors, and the one demo helper that reached into
  the game's imglib (an oversized-chip resize) is a small local
  premultiplied resize instead, so the tools repo stays
  self-contained. Fidelity was checked the batch-1 way: the demo's
  own modules and the port were run on identical synthetic clips and
  punch, callout, montage, ba, the promo wipe and portrait all came
  out byte-identical (sha256) under this machine's ffmpeg; the unit
  tests drive the real CLI against tiny generated clips and pin the
  structural facts (durations, dimensions, the ba pick, the recipe
  sidecar) plus the pure geometry and track math.

- The shot group is complete: batch 2 ports everything batch 1
  deferred. New commands: `wdb shot zoom` (regions of a shot's kept
  full-size original, several as one labeled montage), `wdb shot ocr`
  (local Tesseract reads with an ok/weak/fail rating from confidence,
  x-height, WCAG contrast and an optional expected-text match — the
  measurements are pure Python on the stdlib PNG codec, and a missing
  Tesseract fails in plain words, never a silent skip), `wdb shot
  textsize` (on-screen text sizes per screen and viewport in CSS px,
  with a CI gate mode), `wdb shot movie` (catalog movies recorded
  through Godot's movie maker and cut between their marks; the PNG
  sequence encoder it needs, `encode_seq`, joined media_clip as the
  media port left it), `wdb shot fullmap` (the game's sweep tiles
  stitched into one map with seam scores), `wdb shot review` (PNGs
  staged with a job file for an external reviewer program whose
  report verdict is the result — no reviewer configured is a plain
  failure, never an invented verdict), `wdb shot show` (picture
  sheets staged in one prove-view folder), and `wdb shot tutorial`
  (the How-to-Play manifest check and frame staging). `wdb shot gaps`
  gains the publish-manifest checks (frames present, sha256 current,
  never under assets/) and `--changed <ref>` new-state listing with
  `--advisory`. deps.toml gains an optional viewer entry for show's
  sheet opener. Not ported, by the game-specific rulings: the bake
  inputs/leak/roof/soles analyses and the perf visuals stay with the
  game repos, and movie's `--refs` comparison stays with the media
  compose batch it stands on.

## 0.2.0 — 2026-12-07

- Changelog mechanics adopted — the same scheme as the game repos:
  every change carries one entry file in `changelog/unreleased/`
  (declaring a bump and whether it ships), the version is derived from
  the latest tag plus the pending bumps, CI checks entries on PRs,
  audits pushes to main, and places the release tag on the release PR's
  merge commit. Adds the `wdb doc changelog` command (check / next /
  assemble) that validates entries, derives the next version, and
  assembles a release into CHANGELOG.md. The CHANGELOG's hand-kept
  Unreleased section is retired; its pending entry moved into the
  unreleased folder. Internal release machinery: no shipped tool's
  behavior changes, so this entry is ship: no.

- CI now installs Godot, closing the gap the deps-as-requirement
  change stated openly. The test job in the PR workflow downloads
  the pinned Godot 4.7.2 Linux release from the Godot project's
  official GitHub releases, verifies the archive against the
  release's own SHA512 checksums before unpacking it, and installs
  the binary at the pinned layout the tools discover
  (~/.local/share/godot/), with GODOT_BIN naming it explicitly for
  the steps that follow. A new step then runs `wdb prove deps`
  itself, so a missing declared dep fails the job in plain words
  instead of degrading into skipped tests. With Godot present, the
  prove gates' real-Godot tests (gd-load, import, smoke, warnscan
  against fixture projects) run in CI instead of skipping. No
  workflow in this repo caches downloads, so the archive is fetched
  fresh each run. The README's setup section and the workflow's own
  comments are corrected where they described Godot as the dep CI
  does not install; the deps-as-requirement entry stands unedited
  as the record of the gap this change closes (the changelog rules
  allow one entry per change, and it is that change's record).

- CI now installs the imglib package so its OpenCV-backed tests run
  there instead of skipping. The tests job gains a step,
  `pip install ./packages/imglib`, which resolves the package's
  dependencies (Pillow, numpy, opencv-python-headless) from the
  package's own pyproject — the pins stay in exactly one place, the
  package's metadata, and the deps.toml boundary stands: these are
  the package's deps, not wdbtools deps, and nothing is reclassified.
  A second new step runs the package's own suite
  (`packages/imglib/tests`) in CI; until now nothing ran it there at
  all. With the deps present, the bridge test in
  `tests/test_imglib_package.py` (the package's self-test, run
  standalone) executes instead of skipping, so the repo suite's last
  CI skip is gone. Verified locally in a clean venv built the way CI
  builds it — `pip install ./packages/imglib` resolved cv2 5.1.0,
  numpy 2.5.5, Pillow 13.0.0 — the package suite passes (6 tests),
  the bridge tests pass (4 tests, no skips), and the full repo suite
  passes. The README's Setup section and the bridge test's docstring
  now record that CI installs the package and runs its suite.

- `wdb look context <target> [--root <tree>]`: assemble a bounded
  context packet for an area, system, or keyword from a tree's routes,
  codemap, generated catalog, root docs, design docs, and file names.
  The slice.py packet idea as a single command: priority-ordered
  sections, per-section caps, and a ~12 KB packet cap under the
  contract's stdout budget, replacing ~152 KB of manual context
  assembly. Missing sources and unknown targets degrade to a
  plain-words INFO packet, never an error.

- External dependencies are now a declared, checked requirement of
  this repo instead of tribal knowledge. A new manifest, `deps.toml`
  at the repo root, declares every external program and Python module
  the tools need — today: Python 3.11+ and git (required by the CLI,
  `look changed`, and the changelog checks), ffmpeg and ffprobe
  (required by `wdb media clip`), Godot 4 (required by the prove
  gates, `shot capture`/`flow`, and `ship export`, found via `--godot`,
  `$GODOT_BIN`, PATH, or a pinned install under `~/.local/share/godot/`),
  plus the optional xvfb-run, fc-match, and Pillow — each entry with
  what needs it, how it is found, whether it is required, and how to
  get it. The imglib package keeps its own declared deps in its own
  pyproject; the manifest names that boundary instead of duplicating
  them.

  The new command `wdb prove deps` reads the manifest and reports
  every dep against the current machine in plain words — found, with
  version and where, or MISSING with what needs it and how to get it —
  and FAILs (exit 1) while any required dep is absent, so a badly set
  up machine says so up front instead of degrading into silent test
  skips and confusing failures. On this repo's reference VM it finds
  all 8 declared deps (ffmpeg/ffprobe 8.1.2, Godot 4.7.2 via the
  pinned install) and passes. The README's new Setup section treats
  installing the deps and passing `wdb prove deps` as required setup
  steps, and the "Adding a command" list gains a fifth step: declare
  a new command's external deps in `deps.toml` in the same change.

  Two enforcements land with it. A guard test scans `src/wdbtools`
  for literal subprocess call sites (`subprocess.run(["git", ...])`,
  `shutil.which("...")`) and fails the suite while an invoked program
  is not declared in the manifest; programs reached through a resolved
  variable (the Godot path) are not literal call sites, and the scan
  says so. And CI's test job now installs the declared deps it can —
  ffmpeg, xvfb, fontconfig via apt, Pillow via pip — before running
  the suite, so the media clip tests actually run in CI instead of
  skipping for want of ffmpeg. Godot is the one declared dep CI does
  not install: these workflows have never fetched it and this change
  does not invent a parallel mechanism, so gates/shot tests still
  skip there; that gap is stated in the workflow and here rather
  than hidden.

- The doc group's code-map family: the demo's `docs.py code-map`
  rebuilt as `wdb doc code-map <check|row|patch|sweep>`, on Vira's
  ruling that code-map and its related docs load-graph tooling belong
  in the tools system (overruling the phase-0 audit's game-repo
  classification). The format is the demo's, unchanged: a target tree's
  `design/code-map.md` table, one row per system, live files as
  backtick-ticked paths, bare basenames inheriting the last folder,
  folder ticks covering their children. `check` diffs a tree's live
  .gd files (`scripts/`, `tools/data/`) against the rows — UNMAPPED /
  MISSING / DUPLICATE with the fix named for each; `row` prints the one
  row for a script path or system name instead of reading the whole
  map; `patch` mutates one row (`--add` / `--remove` / `--rename`,
  comma-separated where the demo repeated flags, `--dry-run` writes
  nothing) with the demo's tick-placement rules and BOM/EOL-preserving
  writes through the doc group's shared docio helpers; `sweep` prints
  a per-system coverage checklist. With this, the doc group covers the
  demo's whole docs.py surface. Validated against the frozen demo:
  check reproduces the demo tool's verdict exactly (593 scripts, all
  mapped, PASS), a patch applied by both tools to scratch copies of
  the demo's map comes out byte-identical, and sweep reproduces the
  demo's results including its folder-tick wart (a folder tick is
  checked with `is_file()` and so reports missing) — kept deliberately
  and documented, not silently fixed.

- The rest of the doc group: the demo's `docs.py` rebuilt as three
  registry commands, completing the group alongside `wdb doc changelog`.
  `wdb doc patch` is the sanctioned edit route — `replace` (first
  occurrence, idempotent), `ensure-line`, `set-read-when`, `write`,
  `replace-file`, and `apply` (a JSON plan validated up front) — with
  the demo's safety invariants kept: BOM and line endings preserved on
  every write, a `.py` result that does not compile (or that displaces
  its `from __future__` import) refused before writing, `.gd` text
  normalized to tabs, empty bodies refused (no blanking), targets
  escaping `--root` or pointing into `.git` refused, and `--dry-run`
  throughout. `wdb doc task` is the task-file lifecycle over a tree's
  `design/tasks/` (list / show / new / update / done / index / check)
  with the demo's format rules enforced by `check`; `done` deletes the
  task and unblocks its dependants, and the demo's automatic bullet
  into the game repo's legacy changelog files is now an opt-in
  `--changelog <file>`. `wdb doc tunable` owns the numbers layer in
  `design/tunables*.md` (get / set / add / list / diff): `set` requires
  exactly one matching row, `add` inserts below an anchor row, and
  `diff` fails when one key carries two different Live values. Not
  ported, deliberately: the demo's `patch changelog` / `next-label`
  (superseded by `wdb doc changelog`), its GDScript function surgery,
  the tunables code side (GDScript balance defaults, slider rows,
  enemy stat ranges — the game repos' own balance formats, per the
  audit), `task compact`, the resume/command lint (game-repo wiring),
  and `docs.py code-map` (a game-repo data format). Validated against
  the frozen demo: 248 tunables rows read with no drift, `task check`
  passing on the demo's real 11-task tree, and the full write
  lifecycle (patch, tunable set/add, task new → done unblocking a
  dependant) exercised on a scratch copy of its design tree.

- imglib, the shared image library from the demo's tools, is extracted
  into this repo as a standalone package at packages/imglib — the first
  extraction of the rebuild. It is importable on its own (Pillow, numpy
  and OpenCV are its whole dependency profile; nothing in the wdb CLI
  imports it yet) and brings its own tests: the library's synthetic
  self-test, an overlay test, a subprocess standalone-import proof, and
  the golden-set keying regression ported from the demo's keytest —
  synthetic golden subjects with pinned truth mattes, checked against
  the demo's limits. Two deliberate changes from the source: overlay's
  5x7 glyph table is bundled as imglib.glyphs instead of being imported
  from a sibling tool at draw time, and error messages point at the
  package's own dependencies. The demo's scunet module did not come
  across (torch, a weights download, and a demo-layout cache path; the
  package README records why). The demo repo keeps its vendored copy,
  untouched.

- The demo's `session.py clean`, ported as automatic log pruning:
  `wdb doc prune [--root <tree>] [--max-mb N] [--apply]`. Instead of
  the demo's weekly `--new-week` wipe, pruning is by total size: when
  a tree's `_logs/` exceeds the budget (100 MB by default), the oldest
  runs are deleted first — a run is a stamped summary plus its
  same-stamp companions — until the tree fits. Each job's newest run
  is always kept, so `wdb look summary` always has something to read;
  legacy `summary.txt` files are kept too, and `index.txt` is never
  deleted, only rewritten to the rows whose summary file still
  exists. Because the command deletes, it is a dry-run report by
  default (deletion needs `--apply`), a symlinked `_logs/` is refused
  in plain words, symlinked files are never candidates, and nothing
  outside `<root>/_logs/` is ever touched. It lives in the doc group —
  the repo's writing group, home of the doc-patch library — because it
  deletes; the look group stays purely read-only (Vira's ruling,
  2026-12-07, revising the placement this port first landed with).
  The run-log layout parsing it needs is shared with `wdb look
  summary`, not duplicated. With this, session.py is fully accounted
  for: `summary` and `clean` are ported, and `dump`, `share`, `py`,
  and `scratch-server` are dropped (dump/share were already settled
  as superseded archaeology; py and scratch-server are dropped by
  Vira's 2026-12-07 decision). Validated on a copy of the demo's real
  logs (1,553,945 bytes across four jobs): a 1 MB budget freed
  546,606 bytes across 17 old runs, every newest run survived, and
  `wdb look summary` read the pruned jobs back correctly.

- The look group's find batch: the demo's `find.py` lookups rebuilt as
  eight registry commands — `wdb look xref` (text search, index-first
  with `--expand`), `look func` (one declaration), `look route`
  (routes.yaml door/job cards), `look scenes` (.tscn headers), `look
  facade` (facade + cluster helpers), `look stat` (file shape), `look
  scripts` (.gd function inventory), and `look changed` (git changes
  with sizes, `--since`, `--history`). All take `--root` like `look
  context`, are stdlib-only, and degrade to plain-words INFO results
  for missing targets. The demo's `changed --prior-week` mode is not
  carried over — the week system stays with the game repos. Validated
  against the frozen demo: a route job card is ~0.5 KB against the
  27.6 KB routes.yaml, and a full scripts inventory of 593 files /
  5,981 functions fits the stdout budget at ~1.2 KB. Still to come in
  the look group: the session-summary command (the demo's
  `session.py summary`).

- The look group's session summary, completing the group: the demo's
  `session.py summary` rebuilt as `wdb look summary <job>` — the
  sanctioned brief read of a job's last run log. It reads the demo's
  run-log layout under `--root` (`_logs/<job>/index.txt` plus one
  stamped summary file per run, legacy `summary.txt` as fallback) and
  extracts the brief: job, when, the run index, the verdict (the log's
  final RESULT line), the RESULT tally, the failure lines, and the
  tail, fitted under a hard 8 KB cap however large the raw log is.
  `--run N` picks an older run, `--index` prints only the run index,
  and a job or tree with no runs degrades to a plain-words INFO result
  with exit 0. The rest of session.py is not ported: `dump`/`share`
  are superseded archaeology, and `clean`, `py`, and `scratch-server`
  need their own call; the demo summary's slice/query modes are not
  carried over — the brief read is the command, and the full log is
  only ever read in slices. Validated against the frozen demo: the
  newest prove summary is ~2.3 KB against its 27.7 KB log, and a
  240 KB prove log summarizes to ~3 KB.

- The media group: media.py's clip + sfx halves, the two parts of the
  demo's media pipeline that stay in the tools repo (decision 13; the
  generative half is DepthDriver's). They fit none of the five phase
  groups, so a small `media` group of their own is added to the
  registry (and to CONVENTIONS.md), holding `wdb media clip` and
  `wdb media sfx`. The registry gains two small argument features the
  ports needed: float-typed args and repeatable/variadic args
  (`many`), carried through the CLI parser and both generated
  surfaces.

  `wdb media clip OP IN...` rebuilds the demo's ffmpeg wrapper:
  info, trim, join (any xfade transition), caption (one caption or
  timed --cues), sbs, export (X / GIF / portrait with the X limits
  checked), crop, zoom, fit, wipe, pip, and mark. Inputs are paths
  as given; --root places the default output folder
  (<root>/_logs/clip/) and the tools/data/movies.json that named
  --box regions read. Not ported: the compose layer (spec, montage,
  ba, punch, callout), the promo styling, and the portrait
  subject-tracking fills — their own batch; encode_seq stays with
  the shot group's movie port.

  `wdb media sfx` renders placeholder SFX wavs from a cue spec
  (tools/data/sfx-cues.json in the target tree), with --list,
  --check, --only, --prefix, and --dry-run. The synth (sine / noise /
  mix / cat graphs, mono 22.05 kHz 16-bit) is byte-identical to the
  demo's: sha256 goldens rendered by the demo's own code pin two
  graphs in the tests, and --check against the frozen demo passes
  all 21 of its committed cues.

- The prove group's second batch: the demo's `gate.py` Godot-runtime
  gates rebuilt on the same verification surface as the static checks —
  `wdb prove gd-load` (load scripts inside the real project, autoloads
  present, so a parse or compile error fails; changed + untracked vs
  `--base`, `--files`, or `--all`), `prove import` (headless editor
  import, then a static load of every live script — the import alone
  parses nothing), `prove warnscan` (run the project headless, parse
  warnings/errors/leaks into findings, `--baseline` fails on any NEW
  finding and `--save-baseline` writes the current set; environment
  artifacts never enter a baseline), and `prove build` (the one batch
  gate: import + script-cap + load-graph + gd-load, one verdict;
  `--baseline` adds warnscan). `prove prove` gains `--gates`, adding
  gd-load to its diff-driven selection when scripts change. The demo's
  two near-identical smoke systems become ONE command, `prove smoke`:
  `--mode headless` is the old bot-smokes behaviour (bot/CI), `--mode
  display` the old smokes behaviour (PC, real renderer, xvfb-run when
  no display is live); phases are selected by `--phases` or by the
  target repo's own routes.yaml `smokes:` mapping via `--door`/`--job`.
  All five take `--root` and `--godot` ($GODOT_BIN, PATH, and the pinned
  install are also found), and a tree without a project or a machine
  without Godot degrades to a plain-words INFO, never a fake PASS.
  Stacked on the prove static-checks PR. Not ported: `gate.py release`
  — its release drive is the demo's own game content, not a generic
  gate — and the lint writers; dupes/unused stay slated for the later
  standalone godot-qa kit.

- The prove group's first batch: the demo's `check.py` static checks
  rebuilt as one verification surface — `wdb prove contracts` (the
  demo's tool-cli: every registered handler resolves, the CLI parser
  carries every command, MCP names unique), `prove catalogs` (tool-docs:
  a tree's `generated/` surfaces match the registry, and `wdb ...`
  references in its docs name real commands), `prove script-cap`
  (duplicate `.gd` basenames, strays outside `scripts/`, the 10000-byte
  cap; vendored `addons/` code is not capped), `prove load-graph`
  (routes.yaml vs the design docs it routes), `prove docs-size` (the
  doc size sweep), `prove selftests` (a target repo's unittest suite
  and `--selftest` scripts; missing optional tools are SKIPs), and
  `prove prove` (diff-driven: select the checks a change set needs, run
  them, one verdict). All take `--root` like the look group and degrade
  to plain-words INFO results for trees that lack the thing being
  checked. Validated against the frozen demo: load-graph passes its
  25 doors / 88 jobs / 176 design docs, script-cap passes its 590 own
  scripts (132 vendored addon files set aside), docs-size lists 19 docs
  over the 8 KB sweep limit, and `prove prove` over the demo's freeze
  range selects script-cap + load-graph + docs-size and passes. Still
  to come in the prove group: the Godot-runtime gates (gd-load,
  smokes), the lint writers, and the dupes/unused hygiene checks (the
  audit slates those for the later standalone godot-qa kit).

- The ship group: the demo's `release.py` (web export / Pages)
  rebuilt as five `wdb ship` registry commands — `hash`, `mips`,
  `export`, `postexport`, and `notes` — all stdlib-only, taking
  `--root` like the look group. `hash` is the Pages skip hash with
  the demo's exact input set and digest. `mips` flips texture
  mipmaps on the 3D world imports (with a report-only `--check`).
  `export` runs the Web export pipeline (mips, import, export,
  postexport) and restores the tracked-file side effects afterwards.
  `postexport` stamps an export with a build id taken from the
  binary, and `notes` publishes the version/changelog JSON onto a
  site. Not ported: the week ritual (week-start / week-pin /
  ci-archive — the week system stays with the game repos), archives
  (they stay with the demo repo), release.py's changelog (superseded
  by `wdb doc changelog`), and the published code graphs. The graphs
  (the `game.html` group map, the `tools.html` route map, and their
  data bundles) are game-specific, not portable tooling (Vira's
  ruling, 2026-12-07): this repo does not generate them — each game
  repo owns its own, so the frozen demo keeps its existing pipeline
  and the new game will build its own when it needs one. That ruling
  also settles the graphs' file-level pages (`game-full.html`,
  `tools-full.html`) and the tools health bundle, which an earlier
  draft of this entry listed as a deferred batch here: they are
  game-side concerns, not future work for this repo. Validated
  against the frozen demo: the pages hash is bit-identical
  (2,655 files), notes publishes the demo's real label (1.0.0,
  8 entries), and a `mips --check` on the untouched checkout
  reports the 461 imports the export step flips transiently.

- The shot group: the demo's shots.py and bake.py check rebuilt as
  `wdb shot` evidence commands on a new stdlib PNG codec (`pngimg` —
  no Pillow). `shot capture` takes a posed-camera postcard of one
  scene and `shot flow` runs one scripted shot flow, both driving the
  game through the demo's `--wdb-shot-*` protocol (a fresh tree gets a
  Godot import pass first; a pixel run with no display is wrapped in
  xvfb-run when available); runs are logged in the demo's run-log
  layout, so `wdb look summary shots` reads them back. `shot flows`
  surveys a tree's flows without pictures. `shot diff` (pixel diff of
  two PNGs or folders, masks, ratio limit, optional heatmap PNGs),
  `shot crop` (one region, enlarged), and `shot inspect` (describe /
  blank / contrast facts; a blank image fails) are pure image work.
  `shot gaps` reports UI states with no shot flow and flow problems
  from a tree's shot-flows/states.json. `shot bake-check` verifies
  committed bake PNGs against the stamps in their light sources — the
  check the game crashes without. Not in this batch, by name: movie,
  ocr, textsize, review, show, tutorial, the full-map sweep stitch,
  multi-region zoom montages, gaps --changed and publish-manifest
  checks, the bake inputs/leak/roof/soles analyses (game-side data),
  and the perf visuals (the perf batch). Validated against the frozen
  demo: a 1920x1080 camp capture (2.07 MB, band good), a smoke flow's
  asserts passing headless, gaps clean over 32 states / 49 flows, the
  hub bake stamp matching — and the demo's ground_wear bake correctly
  reported stale (its hash, computed identically under Pillow, does
  not match its stamp).

## 0.1.0 — 2026-12-07

Foundation scaffold:

- `wdb` CLI skeleton with the five phase groups (look / prove / shot /
  ship / doc) and a built-in `about` command in each, proving dispatch.
- The command registry: every command is defined once (name, group, help,
  args, handler path); the CLI parser is built from it.
- Generators that render the MCP tool list (`generated/mcp_tools.json`)
  and the command catalog (`generated/catalog.md`) from the registry,
  plus a `--check` mode that fails if either is stale.
- The tool-contract kit (`wdbtools.contract`): RESULT-line emission,
  hard stdout budgets (lines and bytes) with overflow to a log file,
  and the exit-code conventions (0 ok / 1 findings / 2 usage).
