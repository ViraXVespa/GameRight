## Full setup (opt-in): restructuring into GameRight's layout

**Read this first: full setup is the invasive option.** It is
one large, deliberate change to the repo — docs and scripts
move, the changelog changes shape, the game gains a shot
driver — and
it should be done as its own reviewed piece of work, never as
a side effect of adopting the tools. Do simple first. Nothing
in simple adoption has to be undone to go full later: the
entries, routes, code map, task files, and flow files all
carry over as they are.

(This section states the tier for a Godot game. A non-Godot,
Python-package project adopts the same tier in a different
shape — no code moves, and the engine-only pieces are named
not applicable rather than left unmet — prescribed in the
[next section](full-setup-non-godot.md#full-setup-for-a-non-godot-python-package-project).)

What full setup adds, concretely, for an existing repo:

- **All design docs move under `design/`** (with `git mv`, so
  history follows) and are routed: `routes.yaml` gains a door
  for every doc, and `prove load-graph` runs green over the
  whole doc set instead of the few routed so far. Docs that
  lived in `docs/`, in the repo root, or beside the code are
  superseded by their `design/` locations; links and
  references are updated in the same change.
- **The folder split is adopted wholesale** in the same
  pass: the docs that govern how agents work — procedures,
  checklists, standing rules, wherever they lived, including
  interleaved among the design docs — move under `protocol/`,
  and each folder gains its `README.md` index in the shapes
  [doc.md](../doc/design-documentation-system.md#the-design-documentation-system) specifies,
  the design index carrying its "What does not live here"
  boundary section. The root `AGENTS.md` gains the one short
  pointer section and stays slim. A doc still read from its
  old location is promoted by copy + pointer, never by move,
  per doc.md's moving-and-splitting rules.
- **First-party scripts move under `scripts/`** — the layout
  the Godot checkers verify against — in the same pass as the
  docs (again with `git mv`; `gameright lint move` rewrites
  references for cluster moves). Vendored code stays where it
  lives (`addons/` is excepted, as are `tools/`), and the game
  is re-verified after the move — import, boot, and the gates
  — before the setup is called done. This move is part of the
  tier's definition, not an optional garnish on it: full
  configuration means the tools working against the real
  tree, and a setup that leaves the code where it lay, however
  complete its docs and changelog, is a **partial
  configuration**, not a full one.
- **A code map covering every live script** is built from the
  tree (inventory with `gameright look scripts --root .`,
  one row per system) and held complete by `doc code-map
  check` — it supersedes any hand-kept script or system
  inventory the repo kept elsewhere. Because the scripts now
  sit under `scripts/`, the check's live-file universe — the
  `.gd` files under `scripts/` and `tools/data/` — actually
  contains the project's scripts, so its PASS is a real diff
  rather than an empty one. Confirm that, don't assume it:
  the map's rows name `scripts/` paths throughout, and
  `gameright look scripts --root .` lists the tree's scripts
  under that root. A code-map PASS over a universe containing
  none of the project's scripts is a vacuous pass, and a
  setup that produces one is partial, however green it looks.
- **The remaining doc surfaces are adopted wholesale**: the
  task files become the project's task record
  (`design/tasks/`), and the numbers that live in prose move
  into the tunables tables (`design/tunables*.md`).
- **The changelog discipline is adopted wholesale.** The
  file is reformatted into the scheme — release headings
  rewritten as `## M.m.p — YYYY-MM-DD`, the `## [Unreleased]`
  section retired for good (pending work lives in entry files
  now) — every change carries an entry with no exemptions,
  and the check is wired into the repo's CI so it is enforced
  rather than customary: run `gameright setup ci`, which
  generates the repo's GitHub Actions workflow with one job per
  check surface the tree carries — this check among them (the
  change set diffed against the PR base, the pattern GameRight's
  own `changelog-pr` workflow uses), and `setup ci --check`
  keeps the generated file honest from then on. On another CI
  system, wire the same command by hand — [setup.md](../setup.md)
  lists the raw invocations. Releases are cut with
  `assemble` from then on. What is superseded: the old
  changelog format. The old releases' words are kept — only
  their headings change shape.
- **The shot protocol is implemented in the game**: a shot
  driver that parses the `--gameright-shot-*` family, poses
  the game, writes the PNG, prints `SHOT:` lines, and exits
  cleanly — plus flow files and a `states.json` covering the
  game's main UI states, so `shot capture` / `shot flow` /
  `shot gaps` run for real instead of surveying.
- **The full `tools/data/` set** the project has use for —
  movies, tutorial manifest, text-size contract, SFX cue
  spec, dupes allow and unused hold files — is in place and
  kept current by the checks that read them.

The script move is deliberate, not silent — it happens
inside this reviewed change, references rewritten, the game
re-verified — but under full setup it is not deferrable.
Recording the layout as an open question for later, the way a
simple adoption honestly can, is exactly the partial
configuration this tier rules out: the move is part of what
"full" means. (The godot-qa kit's layout remains configurable
in its Python API — `DupesConfig` / `UnusedConfig` — for
projects on the simple tier that keep a different layout
permanently; that is a simple-tier seam, not a full-tier
option.)

**Full setup is done when these four results hold** — they
are the tier's completion checks, and each is stated so it
cannot pass over an empty tree:

- `gameright doc code-map check --root .` PASSes
  non-vacuously: its live-file universe (`.gd` under
  `scripts/` and `tools/data/`) contains the project's
  scripts — the map's rows name `scripts/` paths, as above.
- `gameright prove script-cap --root .` passes clean
  against the real layout: **no layout strays** (no script
  reported stray for living outside `scripts/`, because none
  does), no duplicate basenames, and no oversize files —
  splitting an over-cap file to threshold is part of the
  setup, so a finished full setup carries none.
- `gameright prove load-graph --root .` PASSes over the
  whole routed doc set.
- `gameright look xref <a function name> --root .` finds its
  hit with **default paths** — no `--path` override pointing
  the tool at where the code used to live.

**Payoff:** the full savings — context, proof, docs, and
evidence all reading one layout, with the checks holding it
that way. **Cost:** the restructure itself, done once, on
purpose.
