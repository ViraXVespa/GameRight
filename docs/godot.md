# gameright-godot — the Godot toolset

Part of [GameRight](../README.md). `gameright-godot` (PyPI) is
the Godot-specific toolset: the Godot-shaped halves of the look
and prove groups, the runtime gates, the lint writers, the ship
group entire (covered in [godot-ship.md](godot-ship.md)), and
the godot-qa hygiene kit, folded into the same distribution
(the kit's `godot_qa` import name unchanged). It stands on
gameright-core, gameright-doc, and gameright-prove; the generic
halves of look and prove are covered in [look.md](look.md) and
[prove.md](prove.md).

## The look group's Godot third: `gameright look <scenes|facade|scripts>`

The .tscn/.gd-shaped members of the look find batch (the batch
is introduced in [look.md](look.md)); they take `--root <tree>`
the same way:

- `scenes` — `.tscn` nodes and attached scripts from scene headers,
  never a scene-body dump. `--path`, `--max-nodes`.
- `facade <path>` — a facade script and its cluster-folder helpers
  (`<stem>/` plus loose `<stem>_*.gd`), by size.
- `scripts` — function inventory per `.gd` file (largest first);
  `--path` names one `.gd` file or a folder of them (default: the
  `scripts/` and `tools/data/` trees), `--top-funcs N` sets the
  largest functions listed per file (default 6), and
  `--names` / `--all-names` are for names only.

## `gameright prove script-cap`

```
gameright prove script-cap --root ~/path/to/game-repo
```

`script-cap` — duplicate `.gd` basenames (any casing), stray `.gd`
files outside the tree's code roots, and the size cap (`--limit`
bytes, default 10000). Under the cap sits the sweep band (issue
#278, the demo's second tier): a script at or over half the cap
and under it is listed as a `BAND` row — working pressure for a
size sweep, never a failure. The roots are `scripts/` and `tools/data/`
by default (so `tools/` and `addons/` are legitimate homes), or the
top-level `code_roots` list the tree declares in
`design/routes.yaml` — a project whose code lives in `src/` declares
`code_roots: [src]` and is judged against its real tree. A tree
whose fixture scripts legitimately live outside its roots — a
benchmark's subject trees, a sample project — declares those
top-level folders in the same file's `stray_ok` list (issue #283,
the demo's STRAY_OK as data): the declaration acquits those files
of the stray rule only, and the cap and the duplicate rule still
judge them. Vendored
`addons/` code is a legitimate home but is not capped or
dupe-scanned — it is not the project's code to rename. A tree whose
only scripts are vendored gets an INFO, not a PASS over nothing.
The oversize and duplicate verdicts ratchet against a cap baseline
(issue #338), file-cap's discipline: `design/script-cap-baseline.json`
records the standing oversize scripts with their sizes and each
duplicate basename with the paths it stands at (`--baseline` names
another file; an empty value disables the ratchet;
`--save-baseline` writes the current debt). Recorded debt stands
at exactly its recorded shape; new or grown debt fails; a recorded
entry that shrank, changed, or resolved fails until the baseline
is re-saved, so the file only ever shrinks. Strays are never
baselined — a stray is a placement error, not standing debt. A
`--limit` override judges under a different cap than the baseline
records, so it never consults or writes one.

## The prove runtime gates: `gameright prove <gd-load|import|smoke|warnscan|build>`

The prove group's second batch: the demo's `gate.py` Godot-runtime
gates on the same surface. They need a Godot binary (`--godot`,
`$GODOT_BIN`, a `godot` on PATH, or the pinned install) and a target
tree with a `project.godot`; without either they degrade to INFO,
like everything else here. Godot runs write the target's `.godot/`
import cache — that is what a gate is.

```
gameright prove gd-load --all --root ~/path/to/game-repo
gameright prove smoke --door hub --root ~/path/to/game-repo
gameright prove build --root ~/path/to/game-repo
```

- `gd-load` — load scripts inside the real project, autoloads present
  (the demo's `gate.py gd-load`): changed + untracked `.gd` vs
  `--base`, or `--files`, or `--all`. A parse or compile error fails.
- `import` — headless editor import (the demo's `gate.py import`),
  then a static load of every live script; `--import` alone parses
  nothing, so the static pass is the point. `--no-static` skips it.
- `smoke` — the phase smokes as ONE command (the demo's `gate.py
  smokes` + `bot-smokes`, whose near-identical names the audit flags):
  `--mode headless` is the bot/CI behaviour, `--mode display` the PC
  one (real renderer, xvfb-run when no display is live). Phases come
  from `--phases`, or from the target's own `routes.yaml` `smokes:`
  mapping via `--door` / `--job`. The flag passed to the game for a
  phase is the tree's own convention, declared as routes.yaml's
  top-level `smoke_flag:` pattern with a `{phase}` placeholder
  (e.g. `smoke_flag: "--acme-phase{phase}-check"`); undeclared, it
  defaults to `--wdb-phase{phase}-smoke`. A declaration that is not
  one string, or has no `{phase}` placeholder, is refused plainly
  before anything runs.
- `warnscan` — warning sweep (the demo's `gate.py warnscan`): run the
  project headless (import, plus a brief boot when it has a main
  scene), parse warnings/errors/leaks into findings, and with
  `--baseline` diff per area — each finding is recorded against the
  run that produced it (import, boot), the diff prints NEW and FIXED
  and fails only on NEW, and rows from an area that did not run
  cleanly are not judged. `--save-baseline` writes the current set.
  Environment artifacts and leaks never enter a baseline (leak counts
  vary run to run, so leaks are never diffed). A baseline saved
  before per-area scoping carries rows with no area: they match
  findings in any area, are never reported fixed, and the diff says
  so — re-save the baseline to scope it. The run-selection surface
  is the demo's, in this scan's own terms: `--areas import,boot`
  runs only the named areas (an area not run is not judged, and the
  report says so), `--list` prints the areas and what each runs
  without running anything, `--repeat N` runs the sweep N times and
  merges the findings — one seen in some sweeps only is reported
  intermittent, and the merged set is what a baseline diff judges —
  and `--out-md <path>` writes the findings as a Markdown document.
  A `--save-baseline` from a scan that did not run every area
  refreshes the areas it ran and keeps an existing baseline's rows
  for the areas it did not cover (a partial scan never erases what
  it did not run; over an unreadable baseline it refuses instead),
  and a baseline saved fresh from a partial scan names the areas
  that have no rows in it.
- `build` — the one batch gate (the demo's `gate.py build --batch`,
  its generic core): import + script-cap + load-graph + gd-load, one
  verdict; `--baseline` adds warnscan.

Not ported: `gate.py release` — its release drive is the demo's own
game content, not a generic gate. The dupes/unused hygiene checks
the demo carried as read-only reports have landed as the godot-qa
kit folded into this toolset — see "The godot-qa kit" at the end
of this page. (The lint writers are the next section.)

## The lint group: `gameright lint <split|move|requal|blanks|about>`

The demo's `lint.py` writer commands — the code-hygiene tools that
restructure GDScript — rebuilt as registry commands. They fit no
phase group (prove verifies and never mutates; doc writes documents,
not code), so, following the media precedent, they have a group of
their own. The demo's read-only lint reports are not
here: dupes and unused live in the godot-qa kit folded into this
toolset (see the end of this page); hostify was not ported.

```
gameright lint split scripts/graphics/light_stamp.gd --plan plan.json --root ~/path/to/game-repo
gameright lint move --stem gear_board --from-dir scripts/ui --to-dir scripts/ui/gear_board --root ~/path/to/game-repo
gameright lint requal scripts/x.gd --check --root ~/path/to/game-repo
gameright lint blanks --root ~/path/to/game-repo
```

`--root` is the tree to work in; for `split` and `requal` it defaults
to the target file's project (found by walking up to project.godot).

- `split <file> [--plan plan.json]` — split a script into a facade
  plus helpers in its cluster folder (`<stem>/`, trimmed names): the
  plan maps helper key -> the funcs/consts/vars to move. Instance
  funcs move too, rewritten host-first (`host.` for facade members
  and Node builtins); the facade keeps one-line delegates for public
  and externally-called funcs. Without `--plan`, the file's items
  are listed with sizes and outside callers.
- `move` — move or rename a facade cluster (`--stem/--from-dir/
  --to-dir`, `--files`, `--plan`, or `--map` for exact renames) with
  `git mv` and rewrite every reference in one pass (exact `res://`
  and bare paths, plus bare old basenames for renames). `.uid`
  sidecars follow; `--wrapper` leaves a one-line wrapper at each old
  path; the run report lands in the tree's `_logs/move-cluster/`,
  readable by `gameright look summary move-cluster`.
- `requal <file>` — qualify names that moved to helper modules:
  bare uses become `Mod.name` (code only; comment/string matches are
  listed, `--all` rewrites them too; `--sym NAME=Mod` skips the auto
  lookup). `--check` also reports BAD-CALLER rows — callers of names
  the file defined at git HEAD and no longer defines.
- `blanks [--path P ...] [--ext md,py,gd]` — collapse consecutive
  blank lines to one. BOM and line endings are kept; blank runs
  inside triple-quoted strings and markdown fences are content and
  kept; changelogs and history files are skipped.

Safety, at the doc-patch bar and above: every refusal happens
before a byte is written (a bad plan, a destination that exists, a
move whose references would dangle — the residual scan runs on the
in-memory post-move tree, where the demo could only report after
moving). Writes are staged with rollback: if a write fails midway,
or a split's result fails the post-write `gd-load` compile check,
the originals are restored. `--dry-run` runs the full check
pipeline and writes nothing; no-op runs report `changed=0`.

## The godot-qa kit

Folded into this distribution is `godot_qa`, the GDScript
hygiene kit — a top-level import package (stdlib-only, its
import name unchanged) carrying the checkers the prove group
bridges to:

- `gameright prove dupes` and `gameright prove unused` are thin
  CLI surfaces over the kit: duplicate-code detection and
  dead-code reporting for GDScript projects, imported lazily so
  a missing kit is a plain-words INFO, never a crash.
- `gameright prove extract` is the kit's gated extract flow: name
  a dupes cluster (by the key `prove dupes --gate` prints) and
  one receiving owner, and it rules on the proposal — the
  duplication measured and over the near-identical bar, no
  do-not-merge pair (`tools/data/do_not_merge.json`) spanned,
  the owner still under the floor with the moved code inside
  it. A cluster the allow file confesses is reported as
  resolved, not refused. The gate moves nothing; the moving
  stays the cutter's work.
- The kit's other half — formatting and style — is not folded
  in: gdtoolkit is the ecosystem's established kit, so it
  enters as a declared external program instead (issue #1005),
  and `gameright prove format` and `gameright prove style`
  stand over it, denominated the way dupes and unused are:
  thin, read-only checks whose findings are the result.
  `prove format` runs gdformat's `--check` reading over the
  tree's scripts — a file it would reformat files as a
  finding, a file it cannot parse files as UNREADABLE with
  the parser's complaint, and no byte is ever written: there
  is no fixing form, because reformatting a tree is the
  author's act, run through gdformat itself. `prove style`
  carries gdlint's findings, each row naming the file, the
  line, the rule that fired and the program's words, judged
  under the tree's own `gdlintrc` where one stands. gdformat
  and gdlint are declared in this toolset's deps (see
  `prove deps` in [core.md](core.md)): a machine without
  gdtoolkit gets the declared, not-installed state named as
  an INFO from either check — never a crash, never a
  silent pass.
- The kit also runs standalone (`python -m godot_qa`), and its
  checker registry, allow files, and project-layout
  configuration are documented in the
  [package README](../packages/gameright-godot/README.md),
  which is the kit's home documentation.
