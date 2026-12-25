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

## `gameright prove release`: the release-mode proof

The demo's gate release returns as `prove release`. `--config FILE` names a
JSON config: `preset` (optional export preset, exported from the copy with
`--export-release`), `drive` (optional drive script added as an autoload in
the copy only), `args` (extra launch arguments), `marker` (output text the
run must print) and `timeout` (seconds, default 240). The run passes when
Godot exits 0, the marker appears and no script error is printed.

Everything runs on a scratch copy; the caller's tree is never edited.
Without a config, or without a Godot binary (`--godot`, `$GODOT_BIN`, PATH),
it fails plainly and says nothing was run.
