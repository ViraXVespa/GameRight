# The runtime gates and script-cap

Status: current plan
Read when: the prove group's Godot half — checks executed inside the real project, and the baselines they ratchet against

The runtime gates are the prove group's second half: where the generic half judges a tree's text, these judge a Godot project by running it. They need a Godot binary (resolved through core's one finder) and a target tree with a `project.godot`; without either they degrade to INFO, like everything in the group. A Godot run writes the target's `.godot/` import cache — that is what a gate is, and the gates do not pretend otherwise.

## The gates

- **`prove gd-load`** — load scripts inside the real project, autoloads present: the changed and untracked `.gd` files against a base, or named files, or all. A parse or compile error fails.
- **`prove import`** — headless editor import, then a static load of every live script. `--import` alone parses nothing, so the static pass is the point; `--no-static` skips it.
- **`prove smoke`** — the phase smokes as one command (the demo's two near-identically named tools, `gate.py smokes` and `bot-smokes`, unified): `--mode headless` is the bot/CI behaviour, `--mode display` the PC one (real renderer, `xvfb-run` when no display is live). Phases come from `--phases` or from the target's own `routes.yaml` `smokes:` mapping via `--door` / `--job`.
- **`prove warnscan`** — a warning sweep: run the project headless, parse warnings, errors, and leaks into findings, each recorded against the run that produced it (import, boot).
- **`prove build`** — the one batch gate, composing the others with script-cap and the load-graph step. Composition has one home; no caller re-assembles the batch by hand.

## Tree-declared conventions

The flag a smoke phase passes to the game is the tree's own convention, declared as `routes.yaml`'s top-level `smoke_flag:` pattern with a `{phase}` placeholder; undeclared, it defaults to the predecessor pattern `--wdb-phase{phase}-smoke`. A declaration that is not one string, or carries no `{phase}` placeholder, is refused plainly before anything runs — the gate judges the declaration's form, not just the game's behaviour.

## Ratchets, not absolutes

Two of these checks judge against a recorded standing state rather than an absolute line:

- **warnscan's baseline**: with `--baseline`, findings diff per area — the diff prints NEW and FIXED and fails only on NEW, and rows from an area that did not run cleanly are not judged. `--save-baseline` writes the current set. A warning the tree already carries is a recorded fact; a new one is the failure.
- **script-cap's baseline**: duplicate `.gd` basenames, stray scripts outside the tree's code roots, and the per-file size cap (default 10,000 bytes) ratchet against `design/script-cap-baseline.json`, file-cap's discipline: the baseline records the standing oversize scripts with their sizes and each duplicate basename with its paths. Under the cap sits the sweep band: a script at or over half the cap is listed as a `BAND` row — working pressure for a size sweep, never a failure.

The tree declares its own shape to script-cap: code roots default to `scripts/` and `tools/data/`, or the top-level `code_roots` list in the tree's `design/routes.yaml`; a tree whose fixture scripts legitimately live outside its roots declares those folders in the same file's `stray_ok` list — the declaration acquits those files of the stray rule only, while the cap and the duplicate rule still judge them. Vendored `addons/` code is a legitimate home but is not capped or dupe-scanned: it is not the project's code to rename. A tree whose only scripts are vendored gets an INFO, not a PASS over nothing.
