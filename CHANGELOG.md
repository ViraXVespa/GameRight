# Changelog

Plain semver, this repo's own cadence (see CONVENTIONS.md).

Pending changes are not written here. Each change carries one entry
file in `changelog/unreleased/`, and a release assembles the pending
entries into this file under the new version's heading. The format
and mechanics are documented in `changelog/README.md`; the tooling is
`gameright doc changelog`.

## 0.1.1 — 2026-12-08

- A new adoption guide for existing game projects
  (docs/adopting.md, indexed from the docs index and linked from
  game-setup.md): the incremental, no-restructuring path —
  install and the deps gate, lookup and prove on the repo as it
  stands, the changelog discipline meeting an existing
  CHANGELOG.md (the base-version derivation, the bracketed-
  heading placement behaviour and its one-time remedy, the old
  Unreleased section's fate), the design-doc surfaces à la
  carte, and shot configuration for a project that does not
  implement the shot protocol yet — plus the state GameRight
  keeps in a repo, file by file, and an opt-in full-setup
  section for owners who want the restructure into GameRight's
  layout. Every command and expected result was verified against
  the real CLI on a scratch existing-shaped Godot project. The
  README gains a "Try it in your game" section carrying the
  canonical copy-paste setup prompt for the reader's agent; the
  same prompt heads the guide, and a new root-suite test asserts
  the two marked copies stay byte-identical.

- The round-5 downtime audit's four findings now refuse in plain
  words instead of dying as tracebacks, and the package-independence
  CI leg tests the change's own builds again.

  `media clip spec` validated a spec's document shape but not the
  numeric fields its runner coerces bare: a caption step's
  `"start": "abc"`, a hold step's `"at"`, or a montage's `"hold_end"`
  escaped `compose._step()` as a ValueError. `spec()` now validates
  the numeric fields the runner consumes (a step's
  start/end/at/dur/sub_size, segment sub_size and callout fields,
  the montage hold_end) at the same load point, refusing as
  ClipError("spec … is not usable: …"). The acceptance is float()'s
  own, and a numeric string is rewritten to the number it names at
  the load: one reader (clip.caption) compares the raw value it is
  handed, so a string the load blessed must not reach it as a string.
  The same gap in `media` track rows is closed: `track.keys()`
  checked that a row carries "t" and a list "box", then float()ed
  them bare, so a string t, a string box entry, or a two-entry box
  tracebacked, through both the track-file and the movies.json
  paths. Rows from every source now validate as [t, x, y, w, h]
  numbers at the load, refusing as ClipError("… is not usable: …").

  `lint move --plan` checked only that its plan is a JSON object,
  then iterated each value as a file list: `{"dest": 5}` died with a
  TypeError. The plan branch now mirrors `lint split`'s validation —
  every value a list of strings — and refuses with the plan shape it
  already named for non-objects.

  `shot movie`'s encode door hard-imported gameright-media, which
  gameright-godot-shot deliberately does not declare (the movie mode
  reaches it lazily; without it the group works and only an encode
  cannot run). In a core+godot-shot-only install the encode died
  with a raw ModuleNotFoundError. The import is now guarded at the
  encode door: `movie_cut` returns "shot movie encoding needs
  gameright-media: pip install gameright-media" as its error, and
  `shot movie` refuses with the same instruction before recording,
  beside the existing ffmpeg check. Declaring the dependency was
  rejected: the media reach is two lazy import sites in one module,
  and the pick-and-choose premise is the package's stated design.

  The package-independence CI leg has been red since PR #59 for a
  different reason than it appeared: its install step ran pip with
  the index enabled and only --find-links at the wheelhouse, and
  pip silently downloaded the published same-version dists — the
  leg ran this change's suites against the last release's code, so
  gameright-godot's allow/hold refusal tests (godot_qa's own, added
  by PRs #52–#59) errored against the stale published godot_qa. The
  tests were never misplaced; the install now mirrors the
  wheelhouse job — third-party deps from the index first, then the
  package with --no-index --find-links wheelhouse — so every leg
  runs against the builds from the change under test.

- Three round-2 audit fixes. (1) `doc patch apply` validated a plan's
  op names and required keys but not their types, and the ops coerce
  with str() as they run — so a plan value of the wrong type was
  silently written into the target document as its Python repr (a
  `new: ["y"]` replace produced the literal text `['y']`) and reported
  RESULT PASS. Plan validation now requires every required field (all
  of them text fields) to be a string, plus `ensure-line`'s optional
  `after`, and refuses in plain words naming the op, the field, and
  what it got (`plan op 1 (replace): "new" must be a string, got a
  list.`). Validation still runs over the whole plan before op 1, so a
  plan with one bad op among good ones writes nothing. (2) `shot diff`
  returned "same" on its sha256 shortcut before either file was read
  as a PNG, so two identical non-PNG files — or the same corrupt frame
  in both runs of a folder diff — reported RESULT PASS. The shortcut
  now stands only when the identical bytes parse as a PNG (one read
  speaks for both sides); an unreadable pair reports `unreadable` and
  FAILs, and a mixed pair's error names the file that actually failed
  to read instead of the pair's label. (3) `ship notes` called every
  unusable data file "missing or empty": a present-but-corrupt
  version.json was misstated, and a non-UTF-8 one escaped the loader
  as an uncaught UnicodeDecodeError. The loader now reports the real
  cause — missing, empty, or could-not-be-read with the reader's
  reason — and the publish note uses it; the publish itself still
  PASSes with `{}` written, as designed. Regression tests cover each
  case, including the mixed-plan atomicity case and byte-identical
  valid-plan and identical-PNG controls.

- GameRight reorganization, step 3: the registry is federated and the
  CLI is renamed. gameright-core now discovers its command providers
  through the `gameright.commands` entry-point group
  (importlib.metadata): each installed toolset distribution declares a
  `register(registry)` callable there, core registers its own commands
  (`doc changelog`, `prove deps` — their definitions moved into
  `gameright.core.definitions`) first, and duplicate command ids across
  providers are a hard error. The built-in toolsets dogfood the
  mechanism: their definitions split from the old `wdbtools.commands`
  into one module per phase group under `wdbtools.definitions`, and
  the root distribution — renamed `wdbtools` → `gameright` — declares
  their entry points; core holds no hardcoded command list. With the
  current toolsets installed the surface is identical in content:
  71 commands, verified definition-for-definition against the old
  registry. The rename: the `gameright` and `gr` console scripts ship
  in gameright-core, `python -m gameright` works, MCP tools are
  `gameright_*`, the generated catalog and MCP list are regenerated,
  and the `wdb` script and name are removed entirely — no shim, per
  Vira's call. `prove catalogs` now validates docs' `gameright ...`
  references. The game-facing protocol flags built inside the shot
  and gates toolsets (`--wdb-shot-*`, `--wdb-dpr`, `--wdb-phaseN-smoke`)
  are unchanged in this step: they are those toolsets' internals, and
  their rename rides with the Godot toolset split. CI's tests job now
  installs the root distribution so the entry points exist, and all
  workflow invocations use the new name.

- GameRight reorganization, step 2: the core machinery is extracted
  into a new `packages/gameright-core` subpackage (dist
  `gameright-core`, import `gameright.core`) — the define-once command
  registry, the tool contract kit, CLI/MCP/catalog generation, the CLI
  framework, the external-deps machinery, and the changelog mechanics.
  The `wdbtools` package now consumes core from the subpackage; the
  `wdb` CLI, all 71 commands, and the MCP tool surface are unchanged.
  The registry's handler-context type moved into core with the
  registry, and the `doc changelog` / `prove deps` handlers now resolve
  from `gameright.core`. Core's own tests live in
  `packages/gameright-core/tests`, CI installs the package and runs
  its suite beside imglib's and godot-qa's, and the changelog release
  machinery also stamps core's `__init__` so the unified version line
  stays stamped everywhere it is read at runtime.

- GameRight reorganization, final step: the README is now the front
  door only, and the usage documentation lives outside it. The
  README keeps the identity, a one-line-per-toolset map, install,
  the setup gate, and pointers — down from 856 lines to ~120. The
  Commands sections it carried moved, lightly edited for their new
  homes and for post-split accuracy, into a new `docs/` tree: one
  page per toolset package (core, look, prove, doc, media, img,
  godot, godot-shot), a page for the ship group the root
  distribution carries, and pages for installing, machine setup,
  setting up a game project to use GameRight, adding a command,
  and the conventions pointer — with `docs/publishing.md` kept and
  linked, and the generated catalog linked (never moved) as the
  exhaustive reference. Two stale claims were corrected in the
  move: the dupes/unused hygiene checks have landed (as the
  godot-qa kit in gameright-godot), and hostify was not ported.
  No command, package, or generated surface changed.

- Fixes the `gameright img` group dying with an uncaught
  PIL.UnidentifiedImageError traceback on an image file that exists
  but cannot be read (found by the hub's round-2 downtime audit of
  GameRight): a text file named .png, or a PNG truncated after its
  header, crashed all five commands — info, compare, key, matte and
  remap — while a missing file refused plainly and sibling commands
  refused unreadable files plainly. Every img builder now loads
  through one shared guard in the command surface, which turns a
  failed load (UnidentifiedImageError / OSError from Pillow) into
  the group's plain FAIL shape — "Input is not a readable image:
  <path> (<reason>). Nothing was read or written.", RESULT FAIL
  with error=input-unreadable — before any work or writing happens;
  `img compare` names whichever side failed to load. Missing-file
  behaviour and every happy path are unchanged. Regression tests
  cover each command through the real CLI with an unreadable file,
  a truncated PNG, and a valid-image control.

- Hardens GameRight's user-maintained JSON readers against malformed
  content (downtime audit findings F5–F8 and F11): the files a game
  project keeps by hand now refuse in plain words instead of dying
  with a Python traceback. `gameright prove dupes --gate` validates
  tools/data/dupes_allow.json at the load — unreadable JSON, a
  non-list top level, or an entry with no "key" FAILs the report
  naming the file and the problem. `gameright prove unused` does the
  same for tools/data/unused_hold.json (entries must name "path",
  "name" and "why"). `gameright prove warnscan --baseline` refuses a
  baseline that is not readable JSON, or not a list of findings,
  beside its existing "baseline not found" refusal, instead of
  crashing after the Godot run it diffs against. In media,
  `clip.region()` and `track.keys()` share a guarded movies.json
  load — unreadable JSON or a missing "movies" object raises
  ClipError("movies.json … is not usable: …") — and a per-frame
  track file refuses the same way when it is not readable JSON or
  its rows lack "t"/"box". Happy paths are unchanged; regression
  tests cover every reader, bad and well-formed.

- Closes the last type-validation gaps in the user-maintained JSON
  loaders (round-3 audit P1–P5 plus one latent sibling): the loaders
  validated a file's shape and a field's presence but not a nested
  value's type, so a wrong-typed value reached code that assumed the
  right type and died with a traceback instead of the plain refusal
  its siblings give. `shot movie` now validates the movies.json
  catalog at the load — "movies"/"scenarios"/"views" must be objects
  whose entries are objects, "sets" an object whose entries are
  lists of names — and refuses with "Bad catalog in
  tools/data/movies.json: …" naming the section, the entry, and the
  expected shape, on both the --list and record paths. `prove dupes
  --gate`'s allow loader requires each entry's "key" to be a string,
  and `prove unused`'s hold loader requires "path"/"name"/"why" to
  be strings, both refusing via DataFileError like their other
  malformations. `shot flows` and `shot gaps` flag a flow whose
  "covers" is not a list ("covers" is not a list) instead of crashing
  on len() or silently miscounting a string's length. `shot textsize
  --from` skips a texts-dump row whose "text"/"path" is present but
  not a string, beside the existing non-numeric-px skip. And ship's
  `_version_label()` catches UnicodeDecodeError like its sibling
  reader, so a non-UTF-8 version.json falls back to "dev" instead of
  escaping `ship export`'s cache-id fallback. Happy paths are
  unchanged; regression tests cover every variant and the
  well-formed controls.

- Two wrong-shape tracebacks left in the media clip paths, found by
  the hub's round-2 downtime audit (P2, P3), now refuse in plain
  words. `media clip`'s region lookup read a movie's "regions"
  values unguarded: a list-valued "regions", an object-valued
  region, or a region list holding a non-numeric entry died with a
  TypeError/ValueError out of `clip.region()`. It now validates
  that "regions" is an object and the named region is a list of
  numbers, refusing as ClipError("movies.json … is not usable:
  …") naming the file and the problem — the shape the file's other
  loaders already use. `media clip spec` refused invalid JSON
  plainly but tracebacked on valid JSON of the wrong shape: a
  top-level list died on `.get`, and an object with neither "in"
  nor "montage" died on a KeyError. `compose.spec()` now checks
  the parsed document's shape before use — it must be an object,
  "steps" a list of objects, "montage" a list, and one of "in" or
  "montage" present — refusing as ClipError("spec … is not usable:
  …"). Happy paths are unchanged; regression tests cover every
  bad shape and the well-formed controls.

- Fixes `gameright prove deps` for installed users (found by the
  hub's downtime audit of GameRight): the deps manifest lived only
  at the repo root and was not shipped in the gameright-core wheel,
  and the manifest lookup assumed a source-checkout layout — so
  anyone who installed GameRight (the PyPI route the install docs
  send them through) got `RESULT FAIL manifest=unreadable` before
  a single dep was checked, even though the install, setup, and
  game-setup docs all name `prove deps` as the finishing setup
  gate. The manifest now travels with the package: a byte-identical
  copy of the repo-root deps.toml is bundled as package data
  (gameright/core/data/deps.toml), and the lookup falls back to it
  when no checkout manifest is found walking up — a checkout's own
  deps.toml still wins when present. A test fails if the bundled
  copy and the declaration ever drift. Installed users also gain
  the manifest-driven resolution the checkout always had (the
  $GODOT_BIN step and the pinned home install in `find_program`),
  which degrades without a readable manifest. Regression tests
  cover the installed-layout resolution, the checkout precedence,
  and the bundle identity.

- Fix to the PyPI publish workflow: the first live dispatch
  failed in the plan job with "Invalid format 'Publishing:
  gameright'". The plan step redirects the script's stdout
  into $GITHUB_OUTPUT, where every line must be a key=value
  output — the script's human-readable "Publishing: ..." line
  went to stdout and corrupted the output format. That line
  now goes to stderr (it still appears in the run log), and
  the `dists=` output line is byte-identical. The whole
  workflow was checked for the same class of bug; the plan
  script's `dists=` line is the only other stdout print under
  a $GITHUB_OUTPUT redirect, and it is a legitimate output.
  Nothing is published by this change.

- Fix to the PyPI publish workflow (PR #44): PyPI trusted
  publishing binds one (owner, repository, workflow, environment)
  configuration to exactly one project, so the shared `pypi`
  environment that worked for the first registration refused the
  second — Vira hit this live registering `gameright-core` after
  `gameright`. Each distribution now publishes under its own
  GitHub environment: the `gameright` metapackage keeps `pypi`
  (its PyPI registration is already correct and stays valid),
  and every other distribution gets `pypi-<name>` —
  `pypi-gameright-core`, `pypi-gameright-doc`,
  `pypi-gameright-media`, `pypi-gameright-look`,
  `pypi-gameright-prove`, `pypi-gameright-img`,
  `pypi-gameright-godot`, `pypi-gameright-godot-shot`. The plan
  job derives the environment name from the distribution name
  and passes it through the matrix to the publish job.
  `docs/publishing.md` gains the per-project environment table
  and says plainly that the `gameright` registration stands
  as-is while the other eight use their `pypi-<name>`
  environments. Nothing is published by this change.

- PyPI publication machinery (Vira approved 2026-12-07): a new
  `publish.yml` workflow that publishes the nine GameRight
  distributions by trusted publishing (OIDC — no stored API tokens
  anywhere) and only ever by hand: `workflow_dispatch` with a
  target of one distribution or `all`, a plan job that refuses any
  ref but `main` and derives the matrix from the tree, one publish
  job per distribution under the `pypi` environment (build +
  `twine check` + the official PyPI publish action, pinned by
  commit), and a summary job that states plainly which
  distributions published and which did not. Nothing publishes on
  push, tag, or pull request, and this change publishes nothing
  itself. `docs/publishing.md` documents how it works, the
  one-time pending-trusted-publisher setup on PyPI that remains
  Vira's to do for each of the nine project names, and the
  release flow — version line first via the changelog machinery,
  then dispatch; published versions are immutable, so a bad
  release is yanked and superseded, never re-uploaded.

- Fix the PyPI summary-length failures the first live publishes
  surfaced: PyPI rejects an upload whose `summary` field exceeds
  512 characters (HTTP 400), a rule `twine check` does not
  enforce. gameright-core and gameright-doc published cleanly at
  0.1.0, but the root `gameright` metapackage's description ran
  ~850 characters and its upload was refused. The root
  description and gameright-godot-shot's (524 characters, over
  the limit and due to fail on its own first publish) are
  shortened to 478 and 466 characters respectively, preserving
  their meaning — the fuller per-toolset detail already lives in
  the packages' READMEs, which are the long descriptions. A new
  test in tests/test_metapackage.py asserts every distribution
  in the tree (root + all packages/*, enumerated from the tree,
  never a hardcoded list) keeps its description within PyPI's
  512-character summary limit, so the rule is caught locally
  from now on. Nothing was republished by this change: the
  shortened summaries take effect with each dist's next release.

- Reframes GameRight's positioning (Vira's decision, 2026-12-08):
  the README, the docs index, the install page, and the root
  distribution's PyPI description now lead with what the
  reorganization already made true — a portable, token-efficient
  agent coding harness for game development, a modular CLI with
  a generated MCP surface for lookup, proof, evidence, and
  design documentation, with the Godot toolsets as first-class
  optional packages rather than the identity. WhatDwellsBelow,
  the worked example the tools grew out of, is presented as the
  worked example rather than the premise. The register stays
  honest and narrow: a focused harness at 0.1.x, not a framework
  or an IDE.

  New page docs/non-godot.md covers the portable path: the
  generic-only install (the six generic toolsets, 32 of the 70
  commands, verified from a clean generic-only venv), what it
  gets and leaves behind, the project surfaces it adopts, and
  the known seams, named plainly and verified live — the deps
  gate reads one repo-wide manifest in which Godot is required,
  so `gameright prove deps` fails on a Godot-less machine even
  for a generic-only install (no generic command shells out to
  Godot); `doc code-map check` diffs against live .gd files, a
  GDScript-shaped assumption inside a generic toolset; and the
  portable claim is structural so far, with a second,
  non-WhatDwellsBelow reference project recorded there as the
  named follow-up that would make it proven. docs/doc.md gains
  a section presenting the doc toolset, the changelog
  machinery, and the log discipline as one design-documentation
  system, with the recommended repo layout for an agent-driven
  project. No code changes; the repo's GitHub About text was
  updated to match, outside this change set.

- Closes the last unguarded comparison-sidecar load, flagged by the
  PR #53 worker: `track.reframe()` read a segment's
  .comparison.json sidecar bare when called with comparison=None,
  so a sidecar that was not readable JSON died as a JSONDecodeError,
  one that was not an object died as a TypeError, and one missing
  "after" died as a KeyError — tracebacks out of the media API
  surface instead of the plain ClipError refusal PR #53 established
  at the montage compose site. The compose site's guard is now one
  shared loader, `track.load_comparison_sidecar`, and both doors
  route through it: a bad sidecar refuses as ClipError("comparison
  sidecar … is not usable: …") from either. The montage flow was
  never exposed (it resolves the recipe before reframe sees it);
  this is API-surface hardening. Happy paths are unchanged;
  regression tests cover reframe's bad-sidecar refusals, its valid
  sidecar, and the explicit-comparison path that never reads the
  sidecar.

- Closes the godot-shot package's remaining malformed-input
  tracebacks (round-2 audit P4–P6) and one godot_qa hold-loader gap
  (Q2). The shot package's JSON loaders caught JSONDecodeError but
  not UnicodeDecodeError, so a non-UTF-8 states.json, flow JSON, or
  .texts.json dump escaped `shot gaps`, `shot flows`, and `shot
  textsize --from-dir` as a traceback while every sibling package's
  loaders already refused plainly; UnicodeDecodeError now rides in
  every JSON-load except tuple in the package (flows, publish
  manifests, states, texts dumps, cover dumps, and the textsize /
  movie / tutorial data files). `shot gaps` also validates the
  states.json "sources" shape up front — a string, an object, or a
  list holding non-objects refuses with a plain line naming the
  required list-of-objects shape instead of an AttributeError inside
  find_states. And a textsize texts row whose "px" is not a number
  ("big", a list) is now skipped like the null-px case the code
  already filtered, instead of crashing the float conversion. In
  godot_qa, `prove unused`'s hold loader now requires the "hold" key
  its own refusal message names: an object without one (a typo'd
  "holds", an unrelated object) silently held nothing and left the
  meant-to-be-held names apply-ready; it refuses plainly instead.
  Happy paths are unchanged; regression tests cover each refusal,
  each skip, and the well-formed controls.

- Finishes the malformed-JSON hardening from the hub's downtime
  audit (findings F4, F9, F10, F12, F13): the remaining places where
  valid JSON of the wrong shape — or tool output in an unexpected
  shape — died with a Python traceback now refuse in the owning
  command's plain words. In the shot group, `gameright shot movie`
  and `gameright shot tutorial` refuse a catalog/manifest that is
  not a JSON object ("… is not a JSON object", INFO found=0, the
  commands' established can't-proceed shape), and `gameright shot
  gaps` refuses a states.json that is not an object the same way.
  A run folder's cover dump without a usable "vp"/"rects" pair is
  skipped by `gameright shot textsize` — like an unreadable one —
  instead of crashing the summary mid-run. The fullmap stitcher
  now honours its own contract on a bad sweep: a sweep.json that
  is not an object, is missing one of its facts, or carries a tile
  entry missing one of px/pz/ux/uy/file/r/c raises a plain
  ValueError naming what is absent ("the sweep looks stale or
  partial; re-run the game's sweep op") instead of a bare KeyError
  or TypeError. In media, a segment's .comparison.json sidecar
  that is not readable JSON, or is not an object naming "before"
  and "after", refuses as ClipError("comparison sidecar … is not
  usable: …") instead of escaping the clip handler, and an
  ffprobe frame rate that is not "num/den" refuses as
  ClipError("ffprobe reported an unusable frame rate …") instead
  of a ValueError out of `media clip info`. Happy paths are
  unchanged; regression tests cover every site, bad and
  well-formed.

- Fixes the shot toolset's bare numeric-coercion tracebacks
  (found by the hub's downtime audit of GameRight, round 4;
  every variant reproduced through the CLI before fixing): a
  user-authored JSON value fed to a bare int()/float() died as a
  traceback with no RESULT line, breaking the contract that the
  last line is always a RESULT line.

  - `shot flow`: the flow header's numeric keys (settle_ms, seed,
    floor, width, height, fixed_fps) are validated where the flow
    is loaded — a new flow_header_error in the flows module, fed
    by a new parse._int helper — and a wrong-typed value refuses
    in plain words ("Bad flow in <file>: "width" is '720p', not
    a whole number", INFO, found=0). The header coercion now
    lives in one shared copy (_cfg_from_flow), which the other
    run paths already used; textsize's run phase, the movie
    compose, and the tutorial manifest check each validate the
    flows they are about to feed it, so no user-authored header
    reaches the coercion unchecked.
  - `shot movie`: movie_catalog_error — the load-time validator
    the earlier catalog fix established — now also checks the
    entry fields the compose path consumes: a movie's fps,
    width, height and header numbers and a scenario's header
    numbers must be whole numbers, a movie's "timeline" and a
    scenario's "steps" must be lists. Both the --list and the
    compose paths refuse a bad catalog at the load; a dict
    "timeline" no longer silently becomes its keys as steps.
  - `shot textsize`: textsize_config_error now validates the
    sections beyond viewports/min_css that the command consumes
    — "allow" (an object of numeric floors keyed by patterns
    that compile), "skip" (a list of patterns that compile),
    "flows" and "gate" (lists of names) — and
    textsize_cover_error also requires "cover" to be an object
    whose shares are numbers, beside the cover-key shape it
    already checked.

  One acceptance question, settled by sibling behaviour and
  recorded here: a numeric string that parses cleanly ("720")
  is still accepted everywhere this change validates — the
  flow header and the movie catalog have always coerced through
  int(), which parses it, and parse._int mirrors _float's
  string-parsing for the same reason. (The textsize config's
  own numeric fields were already stricter — _is_number, real
  JSON numbers only — and "allow" floors follow that file's
  established rule, as min_css does.) A bool is refused as a
  whole number, matching _is_number's exclusion. The happy
  paths are unchanged. Regression tests cover every reproduced
  variant at the helper level and through the CLI dispatch,
  plus the well-formed controls.

- GameRight reorganization, step 4.0 (the micro-step the step-4 audit
  requires before any toolset split): the shared lookup helpers move
  from `wdbtools.look` into gameright-core as `gameright.core.found` —
  the `Found` result type, `_clip`, `_root`, `_rel`, `_walk`,
  `_missing_root`, `_git`, and `parse_routes` (with `_yaml_scalar`) —
  and every importing toolset module (codemap, gates, img, lint,
  media_clip, media_sfx, patch, prove, prune, ship, shot, tasks,
  tunables, and look itself) now imports them from core, so no toolset
  depends sideways on the look module for them. `wdbtools.session`
  moves to `gameright.core.session` with it (the run-log surface both
  `look summary` and `doc prune` stand on; the summary handler string
  follows), and its tests move to the core package's suite. One
  deliberate adaptation: `_root`'s no-`--root` default now walks up
  from the module file to the nearest ancestor carrying a `.git`
  entry instead of counting parents — the count changed with the
  move, and core's other modules already find their checkout by
  walking up to a marker; in a checkout the result is the same repo
  root as before. The command surface is unchanged: the federated
  registry still carries the same 71 commands and the generated
  surfaces show no diff. Also in this step, at Vira's direction: the
  core package tests' two negative CLI tests (and the `--version`
  test) now capture argparse's stderr/stdout, so a green CI log no
  longer carries stray `invalid choice` error lines.

- GameRight reorganization, step 4 (first split): the doc toolset is
  extracted from the root distribution into its own subpackage,
  `packages/gameright-doc` (dist `gameright-doc`, import
  `gameright.doc`, version 0.1.0 on the unified line). The doc group's
  own modules — patch, tasks, tunables, codemap, prune, and the shared
  docio text-I/O support — move there whole, and its command
  definitions move to `gameright.doc.definitions`, registered through
  the `gameright.commands` entry point the package itself declares;
  the root `gameright` distribution drops its doc entry point and
  instead depends on `gameright-doc`, like any consumer of an
  installed toolset. `doc changelog` and the changelog mechanics stay
  in gameright-core, and prune's run-log machinery stays in core's
  session module (both landed earlier); the Godot lint writers, still
  in the root distribution until step 5, now import docio from
  `gameright.doc`. One shared piece moves the other way: the `about`
  handler and its `register_about` helper — used by every group, so
  core's by the standing ruling — move from `wdbtools.definitions`
  into `gameright.core.definitions`, and every built-in provider
  registers its `about` from there. The federated surface is
  unchanged: 71 commands, verified definition-for-definition against
  the pre-split registry (the only diffs are the moved handlers'
  module paths), and the generated catalog/MCP surfaces show no diff.
  The doc group's tests (133) move to the package's own suite; CI
  installs gameright-doc and runs it alongside the other packages'.
  Installing only gameright-core still yields a working CLI carrying
  core's own commands.

- GameRight reorganization, step 4 (fifth and final split) combined
  with step 6's imglib fold: the img toolset is extracted from the
  root distribution into its own subpackage, `packages/gameright-img`
  (dist `gameright-img`, import `gameright.img`, version 0.1.0 on the
  unified line), and the imglib library folds into the same
  distribution — `packages/imglib` and its pyproject cease to exist
  as a separate dist. The surface module (`gameright.img.img`) and its
  definitions (`gameright.img.definitions`) move from `wdbtools`,
  registered through the `gameright.commands` entry point the package
  itself declares; the root `gameright` distribution drops its `img`
  entry point and instead depends on `gameright-img`, like any
  consumer of an installed toolset. The library rides beside the
  surface as the top-level `imglib` import package in the same src
  tree — same modules, same public surface, import name unchanged —
  and the img↔imglib edge stays one-way and lazy: the surface loads
  the library per command, the library imports nothing from the
  surface, the registry, or the repo, and the shot group's stdlib PNG
  codec remains a separate stack by design (not merged). The fold's
  known landmine is defused: `img.py`'s `_package_src()` no longer
  computes the old `packages/imglib/src` path from the module's depth
  in `src/wdbtools`; the checkout fallback now resolves to this
  distribution's own src root, derived from the module's depth in the
  folded layout, and a test pins it there. imglib's own OpenCV
  SystemExit hint — the one name-based install string — now names
  `gameright-img`. The library's declared deps (Pillow, numpy,
  OpenCV) move into gameright-img's pyproject beside gameright-core;
  they stay out of deps.toml, per the standing boundary (deps.toml
  never carried an imglib section — the library's deps were always
  its own pyproject's). Core's deps-scan roots gain both of the new
  package's src dirs (the surface's and the library's), and the
  version lockstep test's pinned set swaps the folded-away
  `packages/imglib/pyproject.toml` for `packages/gameright-img/
  pyproject.toml` — the discovery-based stamper finds the new shape
  on its own, including the surface's new `__version__`. The img
  tests and the library's suite (golden keytest included) move into
  the package's own suite; the root bridge test becomes
  `test_gameright_img_package.py`, carrying the old imglib bridge
  checks (layout, golden set, no-scunet, standalone self-test) beside
  the toolset standalone checks, and the library's standalone probe
  now also pins that importing imglib pulls in neither the surface
  nor the registry. CI installs gameright-img in place of the old
  imglib install and runs the combined package suite in place of the
  imglib suite. The federated surface is otherwise unchanged: 71
  commands, verified definition-for-definition against the pre-split
  registry (the only diffs are the five img handlers' module paths),
  and the generated catalog/MCP surfaces show no diff. Installing
  only gameright-core still yields a working CLI carrying core's own
  commands, and the root distribution without gameright-img simply
  has no img group.

- GameRight reorganization, step 4 (third split): the look toolset's
  generic half is extracted from the root distribution into its own
  subpackage, `packages/gameright-look` (dist `gameright-look`,
  import `gameright.look`, version 0.1.0 on the unified line). This
  is the first split that cuts inside a single module: `look.py`
  held both halves interleaved, so the generic commands — xref,
  func, route, stat, changed — move to `gameright.look.look`, the
  whole of `context.py` moves to `gameright.look.context`, and the
  group's definitions for those commands plus `summary` (whose
  handler is core's session module, as before) and the group's
  `about` move to `gameright.look.definitions`, registered through
  the `gameright.commands` entry point the package itself declares;
  the root `gameright` distribution drops its `look` entry point to
  `look-godot` and instead depends on `gameright-look`, like any
  consumer of an installed toolset. The Godot third of the module —
  scenes, facade, scripts — stays in `wdbtools.look` in the root
  distribution until step 5 moves it to the Godot toolset; the two
  halves share nothing but the helpers in `gameright.core.found`
  (step 4.0), and the tiny `_emit` handler adapter is duplicated in
  both on purpose so neither imports the other. Two seams were
  handled on the way: `context`'s default-root fallback counted
  parents from its old home, so it now walks up to the nearest
  `.git` ancestor like core's `found._root`; and core's deps-scan
  roots are unchanged, because the moved code shells out to nothing
  (its git work goes through core's `_git`, already scanned). The
  federated surface is unchanged: 71 commands, verified
  definition-for-definition against the pre-split registry (the
  only diffs are the six moved handlers' module paths), and the
  generated catalog/MCP surfaces show no diff. The generic look
  tests move to the package's own suite (the stat tests travel with
  their command, out of the mixed SceneFacadeStatTests class, whose
  scenes/facade remainder stays in the root suite until step 5);
  CI installs gameright-look and runs its suite alongside the other
  packages'. Installing only gameright-core still yields a working
  CLI carrying core's own commands, and the root distribution
  without gameright-look still serves the Godot look commands.

- GameRight reorganization, step 4 (second split): the media toolset
  is extracted from the root distribution into its own subpackage,
  `packages/gameright-media` (dist `gameright-media`, import
  `gameright.media`, version 0.1.0 on the unified line). The media
  group's modules move there whole, renamed for their new home —
  clip (ffmpeg/ffprobe clip edits), compose, promo, and track (the
  compose layer standing on clip), and sfx (the stdlib placeholder
  SFX synth) — and its command definitions move to
  `gameright.media.definitions`, registered through the
  `gameright.commands` entry point the package itself declares; the
  root `gameright` distribution drops its media entry point and
  instead depends on `gameright-media`, like any consumer of an
  installed toolset. The one reverse edge is rewritten in the same
  change: the shot group, still in the root distribution until
  step 5, now lazily imports `gameright.media.clip` at its two movie
  sites (encode and readback), and core's deps-scan test gains the
  media package's src dir as a scan root, so the ffmpeg/ffprobe call
  sites stay covered by the undeclared-program guard now that they
  live outside `src/wdbtools`. The federated surface is unchanged:
  71 commands, verified definition-for-definition against the
  pre-split registry (the only diffs are the two moved handlers'
  module paths), and the generated catalog/MCP surfaces show no
  diff. The media group's tests (47) move to the package's own
  suite; CI installs gameright-media and runs it alongside the
  other packages'. Installing only gameright-core still yields a
  working CLI carrying core's own commands.

- GameRight reorganization, step 4 (fourth split): the prove
  toolset's generic half is extracted from the root distribution
  into its own subpackage, `packages/gameright-prove` (dist
  `gameright-prove`, import `gameright.prove`, version 0.1.0 on the
  unified line). Like the look split before it, this one cuts inside
  a single module: `prove.py` held both halves interleaved, so the
  generic checks — contracts, catalogs, load-graph, docs-size,
  selftests — and the diff-driven prove umbrella move to
  `gameright.prove.prove`, and the group's definitions for those
  commands plus the group's `about` move to
  `gameright.prove.definitions`, registered through the
  `gameright.commands` entry point the package itself declares; the
  root `gameright` distribution drops its `prove` entry point to
  `prove-godot` and instead depends on `gameright-prove`, like any
  consumer of an installed toolset. (`prove deps` is core's own
  definition and does not move.) The Godot half of the group —
  script-cap and the godot-qa bridges (dupes, unused) in
  `wdbtools.prove`, and the runtime gates in `wdbtools.gates` —
  stays in the root distribution until step 5 moves it to the Godot
  toolset; the two halves share nothing but the helpers in
  `gameright.core.found` (step 4.0), and the tiny `_emit` handler
  adapter is duplicated in both on purpose so neither imports the
  other. Three seams were handled on the way. First, the umbrella
  selects two Godot-side checks for .gd changes — script-cap, and
  gd-load under `--gates`, whose lazy `from .gates import` was the
  same-module case of the same edge: both now resolve through a
  lazy, optional import of the future `gameright.godot` toolset,
  and with that toolset absent (the normal case until step 5) each
  degrades to a plain-words INFO that says why, never a crash and
  never a hard dependency of gameright-prove; this is the one
  intended behavioural delta, and both directions of the seam are
  tested (absent degrades; a stand-in toolset's checks run). The
  gates' own build gate, which borrows load-graph, now imports it
  from gameright-prove — the root distribution depending on an
  installed toolset, the direction the splits are built on.
  Second, the umbrella's tools-shaped sniff keeps its generated/
  and src/wdbtools clauses and gains a packages/ clause (a row of
  gameright-* toolset dirs), since the layout it was written
  against is exactly what step 4 is dissolving. Third, `prove
  catalogs`' doc-reference pattern now derives its group set from
  the registry instead of a hardcoded list that had silently
  stopped covering the media, lint and img groups — on this repo's
  own docs the checked references rise from 133 to 177, all naming
  real commands. Core's deps-scan roots gain the new package's src
  dir, because the selftests runner's subprocess call sites moved
  with it. The federated surface is otherwise unchanged: 71
  commands, verified definition-for-definition against the
  pre-split registry (the only diffs are the six moved handlers'
  module paths), and the generated catalog/MCP surfaces show no
  diff. The generic prove tests move to the package's own suite
  (the script-cap and dispatch remainders stay in the root suite
  until step 5); CI installs gameright-prove and runs its suite
  alongside the other packages'. Installing only gameright-core
  still yields a working CLI carrying core's own commands, and the
  root distribution without gameright-prove still serves the
  Godot prove commands.

- GameRight reorganization, step 5 (final PR): the shot group
  leaves the root distribution for its own Godot toolset
  distribution, `gameright-godot-shot` (import
  `gameright.godot_shot`), and its 3,067-line monolith is
  decomposed along its own seams: `protocol` (the shot protocol
  contract), `driver` (launching Godot; the capture / flow
  handlers), `flows` (flow files, the survey, gap analysis, the
  bake check), `record` (the textsize / movie / fullmap /
  tutorial modes), `images` (the post-capture PNG commands),
  `imgops` + `pngimg` (the shared image operations and the
  stdlib PNG codec — the group's deliberate duplication, never
  imglib, kept by design), `parse`, and `definitions`. The
  command surface is unchanged (70 commands; only the shot
  handlers' module paths moved), the group's tests move with it,
  and the root distribution now carries only the ship group.

  The same PR renames the shot protocol flags (Vira's ruling:
  gameright-shot only, no compatibility spelling). The family
  `--wdb-shot`, `--wdb-shot-seed=`, `--wdb-shot-show=`,
  `--wdb-shot-floor=`, `--wdb-shot-out=`, `--wdb-shot-scale=`,
  `--wdb-shot-settle-ms=`, `--wdb-shot-scene=`,
  `--wdb-shot-zoom=`, `--wdb-shot-hud=`, `--wdb-shot-width=`,
  `--wdb-shot-height=`, `--wdb-shot-px=`, `--wdb-shot-pz=`,
  `--wdb-shot-steps=`, `--wdb-shot-frames=`,
  `--wdb-shot-nopix=1`, `--wdb-shot-texts=1` and
  `--wdb-shot-aim=0` is now spelled `--gameright-shot-*`, and
  the family's one outlier — the display-scale override a game's
  UI text layer reads during shot runs, `--wdb-dpr=` — is now
  `--gameright-shot-dpr=`. Nothing in GameRight emits or accepts
  the old spellings.

  The recorded trade (Vira, 2026-12-07): the rename ends
  GameRight's ability to drive the frozen WhatDwellsBelow demo,
  whose shot tool parses only the old flags — a deliberate,
  accepted loss (no automation breaks; the demo never invoked
  GameRight and still shoots itself with its own runner). The
  package README records the trade and the obligation it
  creates: the shot flows are to be retested against the new
  WhatDwellsBelow game repo once it is complete enough to
  drive, since the demo can no longer serve as the validation
  target.

- GameRight reorganization, step 5 (PR 2): the Godot toolset splits
  out into `packages/gameright-godot` (dist `gameright-godot`, import
  `gameright.godot`), and the godot-qa kit folds into it. The new
  package carries the prove group's Godot half — script-cap, the
  runtime gates (gd-load / import / smoke / warnscan / build), and
  the godot-qa bridges (dupes / unused) — the look group's Godot
  third (scenes / facade / scripts, with the `gd_funcs` parser), and
  the lint writers (inside this package, since a split's post-write
  verification runs the gates' gd-load). The root distribution's
  residual `look-godot` / `prove-godot` entry points retire; the
  package registers the same three provider names through its own
  entry points and joins the root distribution's dependencies.
  `packages/godot-qa` and its pyproject cease to exist: the kit
  rides inside gameright-godot as the top-level `godot_qa` import
  package (Vira's fold ruling — modules byte-identical, its tests
  and README folded into the package's, the `godot-qa` console
  script kept), and the prove bridges reach it lazily as before.
  Godot binary discovery is consolidated: the gates', ship's, and
  shot's three diverged resolvers (ship's and shot's had no
  pinned-install fallback; shot's had no existence check) are
  retired into gameright-core's one deps-driven finder
  (`gameright.core.deps.find_program`, over deps.toml's [godot]
  entry), so what `prove deps` reports is what the tools run.
  Verified definition-for-definition: the registry is 70 commands
  before and after, with the only diffs the fifteen moved commands'
  handler paths (`wdbtools.gates/prove/look/lint` →
  `gameright.godot.*`); `prove contracts` passes and the generated
  surfaces are byte-unchanged (they never embedded handler paths).
  Partial installs verified both ways: core-only yields core's two
  commands, and the root without gameright-godot loses exactly the
  Godot commands while the prove umbrella's Godot selections degrade
  to their plain-words INFO. Behaviour-identical reorganization;
  nothing about what any command does changes — except that `ship
  export` and `shot capture` now find a Godot that lives only as
  the pinned home install, which their old resolvers missed.

- GameRight reorganization, step 5 (first PR): `gameright ship hash`
  is retired — a pure deletion. The command hard-coded the frozen
  demo's file set (its export inputs, its scripts/scenes/assets
  layout): it was the one game-specific residue in the toolset, a port
  with no consumer in either game repo. The demo already carries the
  original implementation (`tools/lib/release/pages_game_hash.py`,
  driven by its own Pages pipeline), so nothing lands in the demo —
  its existing copy is simply the only home again, and because the two
  implementations were identical, no hash value changes anywhere. The
  command, its registry definition, its tests, and its generated
  catalog/MCP entries are removed; the surface drops 71 → 70 commands,
  and the rest of the ship group (mips, export, postexport, notes) is
  unchanged.

- Step 7 of the GameRight reorganization: the metapackage, the CI
  independence matrix, and PyPI-readiness (readiness only — nothing is
  published; publication stays Vira's later call).

  The root `gameright` distribution is now a true metapackage: its
  dependencies are exact `==` pins on all eight toolset distributions
  at the unified version, so `pip install gameright` reproduces one
  tested combination and matched versions are the supported
  configuration for partial installs. The pins are part of the version
  line — the changelog stamper rewrites them at release time alongside
  every version file, and the lockstep check now folds them in, so a
  stale pin fails a test instead of drifting. A root test also asserts
  every pinned name is a real `packages/*/` distribution and every
  distribution in the tree is pinned.

  There is a LICENSE at last: the MIT text at the repo root, copied
  into every package tree, and every distribution declares it the
  PEP 639 way (`license = "MIT"` SPDX string plus `license-files`,
  setuptools floor raised to >=77) so the license text actually ships
  inside every sdist and wheel. Every pyproject also gains the author
  and project URLs PyPI renders.

  CI gains the legs that prove the pick-and-choose promise: a matrix
  generated from `packages/*/` (never hand-listed) installs each
  package alone into a clean venv from the built wheelhouse and runs
  its own suite, and a wheelhouse job installs the metapackage from
  the built wheels with no index for the GameRight distributions and
  smokes the full 70-command registry plus one command per group. A
  build job now builds every distribution as sdist + wheel and runs
  `twine check` over the results. Making the legs real surfaced what
  they exist to surface: gameright-media's Pillow need — previously a
  lazy import and a prose note — is now a declared dependency (its
  own suite exercises it), and a handful of tests in core's and
  prove's suites that assert against the whole federated surface now
  skip in a single-package install and run in the full-install job,
  where they belong.

- Fixes a crash in `gameright shot textsize` (found by the new
  WhatDwellsBelow game's shot-protocol retest): a `cover` key in
  a game's tools/data/text-size.json that lacks the "/" of the
  "flow/state" form died with an uncaught ValueError traceback
  from textsize_covers. The textsize command now validates the
  cover keys when the config loads and refuses in plain words —
  "Bad cover in tools/data/text-size.json: cover key 'X' is not
  "flow/state": cover entries are "flow/state": share — ..."
  (INFO, found=0, the command's established can't-proceed
  shape) — before any capture or measuring happens. Keys with
  an empty flow or state part are refused the same way.
  Regression tests cover the helper and the CLI dispatch, bad
  and well-formed.

- Hardens `gameright shot textsize` against the remaining
  malformed-input shapes of the class the cover-key fix began
  (found by the hub's downtime audit of GameRight): a config
  missing "viewports" or "min_css", a viewport spec with the
  wrong number of elements, and a config that is valid JSON but
  not an object all died with uncaught KeyError / IndexError /
  AttributeError tracebacks, and so did two run-folder shapes —
  a texts dump whose filename has no "-" and a texts row with
  no "text" field. The command now validates the config's shape
  when it loads (an object carrying a "viewports" object of
  [width, height, dpr] specs and a numeric "min_css") and refuses
  in plain words — "Bad config in tools/data/text-size.json: ..."
  (INFO, found=0, the command's established can't-proceed
  shape) — before any capture or measuring happens; a non-object
  config is refused the same way. In a run folder, a texts dump
  that is not named NN-<state> is skipped like an unreadable one,
  and a row without "text" is reported with an empty string
  instead of crashing the summary. The happy path is unchanged.
  Regression tests cover each variant at the helper level and
  through the CLI dispatch.

- Adds the token-efficiency benchmark suite under benchmarks/ —
  repo tooling, not shipped in the packages. The suite tests
  GameRight's headline claim (an agent with the harness spends fewer
  tokens than the same agent with plain shell/grep/file tools) on a
  real codebase: GDQuest's Godot Open RPG, cloned by the runner at a
  pinned commit (fetch-don't-vendor), with one job — add a Guard
  combat action for Baloo — run under three arms: WITHOUT (pristine
  clone), WITH-SIMPLE and WITH-FULL (the clone after that tier's
  measured adoption). The setup phase is a first-class measured cost:
  a setup agent per tier receives exactly the canonical "Try it in
  your game!" prompt published with the adoption guide, verbatim,
  and its session tokens are recorded with the prompt's SHA-256 for
  provenance; the summary reports per tier the setup cost, per-job
  cost, savings vs WITHOUT, and a break-even repetitions estimate
  with its assumptions stated. Token counts come from Muse's
  per-agent usage records (agent.agent_message_token_usage summed by
  agent_id; headline is input + output, split reported). The job's
  success check is mechanical and calibrated: a headless behavioural
  driver over the game's own Battler seams (15 assertions) plus a
  boot-error baseline and the changelog-entry assertion — it fails
  on the pristine tree, passes on a hand-built solution, and fails
  on a mutant whose Guard never expires. The job runs a two-prompt
  matrix — a direct anti-drift wording and a loose, casual wording of
  the same job, both fixed and hash-recorded per result row and
  judged by the same check — so the results show whether the
  harness's advantage holds under loose prompting; drift is recorded
  per run as an observation, never a score. Environment control is
  specified per arm and verified before every run (WITHOUT: neither
  the CLI nor the GameRight MCP surface present; with arms: PyPI CLI
  plus the MCP surface verified connected — a run on a silently-dead
  MCP surface is invalid and re-run, not recorded), with the verified
  state recorded in each row and enforced by the recorder. The results record starts
  empty by design: setup trials wait for the 0.1.1 publish carrying
  the canonical prompt, since the measured setup is that published
  prompt. The protocol names its confounds plainly, including that
  one repo plus one job is an anecdote generator.

- The changelog release stamper is discovery-based: instead of a
  hard-coded list of three version files, assemble now finds every
  version file in the tree — the root and `packages/*/` pyprojects
  with a static version, and every `__init__.py` under a `src/` tree
  that assigns `__version__` — and stamps them all. The old list
  silently missed gameright-core's own pyproject, godot-qa's
  pyproject and `__version__`, and imglib's pyproject, so the next
  release would have desynced the unified version line. A lockstep
  test in core's suite now asserts every discovered version file in
  the checkout agrees, so a future desync fails a test instead of
  drifting silently; the core package test that pinned the literal
  `version = "0.1.0"` derives the expected version from the root
  pyproject instead.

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
