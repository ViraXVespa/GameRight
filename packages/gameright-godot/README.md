# gameright-godot

The Godot toolset of [GameRight](../../README.md) **and** the
godot-qa hygiene kit, folded into one distribution (GameRight
reorganization, step 5): the Godot-shaped commands and the kit they
bridge to ship together — but the dependency direction stays
one-way. It stands on [gameright-core](../gameright-core) (plus
gameright-doc for the lint writers' text I/O and gameright-prove
for the build gate's load-graph step) and registers its commands
through core's federated `gameright.commands` entry point, exactly
as a third-party toolset would; installing only gameright-core
yields a working CLI without these groups.

- `gameright.godot.gates` — the prove group's runtime gates:
  `gameright prove gd-load` (load scripts inside the real project),
  `prove import` (headless editor import + static load), `prove
  smoke` (the phase smokes, headless/display modes), `prove
  warnscan` (a run's warnings parsed into findings, diffed against
  a baseline), and `prove build` (the one batch gate composing the
  others with script-cap and load-graph).
- `gameright.godot.prove` — `prove script-cap` (duplicate .gd
  basenames, strays, the per-file size cap) and the godot-qa
  bridges, `prove dupes` / `prove unused` / `prove extract` /
  `prove depgraph`:
  thin surfaces over the folded kit below, imported lazily so
  this module stays stdlib-only at import time and a missing
  kit is a plain-words INFO, never a crash.
- `gameright.godot.look` — the look group's Godot third: `look
  scenes` (.tscn nodes and attached scripts, headers only), `look
  facade` (a facade script and its cluster helpers), `look
  scripts` (the GDScript function inventory, via this module's
  `gd_funcs` parser).
- `gameright.godot.lint` — the lint group's GDScript hygiene
  *writers*: `lint split`, `lint move`, `lint requal`, `lint
  blanks`. They live in this package because a split's post-write
  verification runs the gates' gd-load — the functional dependency
  and the code it depends on ship together.
- `gameright.godot.ship` — the ship group entire: `ship mips`,
  `ship export`, `ship check`, `ship postexport`, `ship notes` —
  release exports for a Godot tree's declared target (Pages or
  itch.io). It is the one group that is Godot-shaped whole rather
  than in part, and the last to leave the root distribution: it
  lived in the old `wdbtools` package until issue #98 moved it
  here and made the root `gameright` dist a pure metapackage.
- `godot_qa` — the hygiene kit itself, a top-level import package
  in this same distribution, its import name unchanged:

  ```python
  from godot_qa import checkers
  report = checkers.get("dupes").run("/path/to/project")
  print(report.result_line())
  ```

  | Module | What it does |
  |---|---|
  | `checkers` | The checker registry — the hygiene suite's front door. Each checker is one registry entry plus one module; new checkers slot in here. |
  | `model` | `Report` (checker, status, counts, lines, fields) and the `Checker` protocol. Every checker returns a Report whose `result_line()` speaks the tools' `RESULT` grammar. |
  | `dupes` | Duplicate-code detection: duplicate functions (exact / same-shape / near), repeated literal-free blocks, literal-blind repeats, adjacent literal-only call runs, and token-level clones. With `gate=True`, rows are checked against the tree's dupes allow file. |
  | `dupes_gate` | The allow-file mechanics: which rows are gated, stale-entry detection. Also the do-not-merge list's loader — the extract flow's curated pairs that must stay separate. |
  | `dupes_clone` | The token-stream clone detector (verbatim from the demo). |
  | `extract` | The extract gate: one named extraction proposal (a dupes cluster key plus a receiving owner) judged against the demo's gated flow — measured duplication at the gate's bar, the do-not-merge list, the receiving owner's floor. Read-only; not a `checkers` sweep, since it judges a proposal, not a tree. |
  | `unused` | Dead-code report: unreachable files and functions/variables nothing reaches, by reference graph from the project's real roots (autoloads, the main scene, scene connections and signal names, flow data, lifecycle hooks). Report only — nothing is ever deleted. |
  | `depgraph` | Dependency-policy judgement: the reference graph's file edges judged against the policy the tree declares in `design/deps.yaml` — dependency groups claimed by path patterns, forbidden cross-group dependencies (each violation names the policy line that forbids it), and a per-edge allowlist whose entries carry written reasons (an entry without a reason is refused; one matching no standing violation is stale and fails). A tree declaring no policy is a plain-words INFO. |
  | `graph` | The reference-graph builder `unused` and `depgraph` stand on: declarations, calls, scene/text roots, reachability, the hold file. |
  | `cli` | The standalone command line (`python -m godot_qa`, or the `godot-qa` console script this distribution installs). |

  The kit imports nothing from the toolset, the registry, or the
  rest of the repo — standard library only. The toolset reaches it
  lazily, per command; it never reaches back.

Godot discovery is no longer any of these modules' own code: the
gates, ship's export, and shot's capture had each grown a resolver
and they had diverged (ship's and shot's had no pinned-install
fallback, so they found no Godot on a machine where Godot lives
only as the pinned home install). All three now resolve through
gameright-core's one deps-driven finder
(`gameright.core.deps.find_program`, over deps.toml's `[godot]`
entry) — what `gameright prove deps` reports is what the gates run.

## Install and dependencies

```
pip install packages/gameright-godot        # from the GameRight repo
pip install -e packages/gameright-godot     # editable, for development
```

Dependencies are declared in `pyproject.toml`: gameright-core,
gameright-doc, and gameright-prove — the toolset's own foundation
and the two generic toolsets its code composes. The godot_qa kit
itself is **standard library only**, so it runs anywhere Python
does. Running the gates also needs a Godot 4 binary — an external
dep, declared in this toolset's own `deps.toml` (`gameright prove deps`
reports it), never a Python dependency.

## Run the kit standalone

```
python -m godot_qa dupes --root /path/to/project
python -m godot_qa unused --root /path/to/project
python -m godot_qa depgraph --root /path/to/project
python -m godot_qa all --root /path/to/project
godot-qa dupes --root /path/to/project --gate
```

`dupes` finder mode always ends `RESULT INFO` (it reports; it does
not judge). With `--gate`, rows that must be allowed — every `run`
row, plus any row at or above `--gate-score` (default 12) — fail
the run unless the tree's allow file (`tools/data/dupes_allow.json`
by default) carries them with a `why`; a stale allow entry fails
too. `unused` ends `RESULT PASS`: the sweep is a report, and its
counts name every category (orphan_file, unused, shadowed,
dead_chain, unused_var, write_only_var, init_only_var,
arity_mismatch, debug_only, ambiguous, plus the decl/facade_auto
legacy buckets and the apply_ready/apply_refused split).
`depgraph` judges rather than reports: it ends `RESULT FAIL`
while a forbidden cross-group edge stands unallowed (or an allow
entry stands stale), `RESULT PASS` when every forbidden edge is
absent or allowed with its reason on the record, and `RESULT
INFO` on a tree that declares no policy in `design/deps.yaml`.

Both checkers read a tree; neither writes to it. The demo tools'
writer commands (apply, docfix, split, move) deliberately did
**not** come across into the kit — the kit checks, it does not
edit. (The writers that did come across are the lint group's,
above.)

## Project layouts

The checkers default to the layout the demo (and the new game)
use: live GDScript under `scripts/` and `tools/data/`, Python
under `tools/`, scenes and `project.godot` at the root, the dupes
allow file at `tools/data/dupes_allow.json`, the unused hold file
at `tools/data/unused_hold.json`, the dependency policy at
`design/deps.yaml`. A different layout is
configuration, not code: pass a `DupesConfig` / `UnusedConfig` /
`DepsConfig` to
the checkers' `run()` (see the dataclasses in `dupes.py`,
`unused.py` and `depgraph.py`).

## Tests

```
pip install -e packages/gameright-godot     # or PYTHONPATH=packages/gameright-godot/src (plus the core/doc/prove srcs for the toolset tests)
python3 -m unittest discover -s packages/gameright-godot/tests
```

- `test_gates.py` — the runtime gates: pure logic, degradation,
  dispatch, and (when a Godot binary is available) real headless
  runs on fixture projects.
- `test_lint.py` — the hygiene writers: every refusal case asserts
  the whole tree is byte-for-byte unchanged afterwards.
- `test_look.py` — the Godot third of look: scripts, scenes, facade.
- `test_prove.py` — script-cap and the Godot half's dispatch.
- `test_checkers.py` / `test_dupes.py` / `test_unused.py` /
  `test_deps.py` — the
  folded kit's own suite: the registry and Report shape, a fixture
  tree with planted duplicates (finder kinds, stable row keys, the
  gate: fail → allow → pass → stale entry fails), a fixture
  Godot project with planted dead code, and a fixture project
  whose declared dependency policy is judged (conforming passes,
  a forbidden edge fails naming its policy line, an allowlisted
  edge passes with its reason, a reasonless entry is refused).
- `test_standalone.py` — subprocess proof that the kit imports and
  runs with only this package's src on `sys.path`, from an
  unrelated directory, with no `wdbtools` anywhere.

## Validation against the frozen demo

Run against a clean clone of the frozen WhatDwellsBelow-demo tree,
the kit agrees with the demo's own tools **exactly**:

- dupes: identical counts (`exact=3 shape=0 near=3 block=15
  nblock=18 run=0 clone=135`, 174 findings) and all 174 rows
  identical, stable keys included.
- unused: identical counts in every category (orphan_file=7,
  unused=4, shadowed=36, dead_chain=8, unused_var=10,
  write_only_var=62, init_only_var=8, arity_mismatch=0,
  debug_only=129, ambiguous=555, decl=45, facade_auto=1,
  apply_ready=23, apply_refused=87) and identical row sets,
  including the apply-ready and apply-refused sets.

(The demo checkout on disk reports more dupes findings — 250 —
because its `tools/depthdriver` submodule is populated and it has
untracked files; the comparison above is same-tree, clone vs
clone.)

## Provenance and licence

The toolset modules were extracted from this repo's root
distribution (`wdbtools.gates` / `wdbtools.prove` /
`wdbtools.look` / `wdbtools.lint`) in step 5 of the
reorganization, themselves ports of the frozen WhatDwellsBelow
demo's gate/lint tooling. The kit was extracted from the demo's
`tools/lib/lint/` (the frozen WhatDwellsBelow-demo repo) — same
author and owner (Vira X. Vespa), MIT licence, same as this repo.
The demo keeps its copies, untouched; these are the copies that
move. The kit lived as the standalone `packages/godot-qa` dist
until the reorganization folded it into this distribution (step
5): one dist carries the Godot toolset and the kit its bridges run
on, the `godot_qa` import name kept.

What the kit's extraction changed, deliberately:

- Every demo path literal became configuration (`DupesConfig`,
  `GraphConfig`, `UnusedConfig`); the defaults are the demo's
  layout.
- The demo tools' log-writing, summary files and `_logs/` output
  are gone: a run returns a `Report` and the caller decides what
  to do with it.
- The writer half of the demo's unused tool (apply / docfix /
  chunk planning) did not come across. `verified()` / `refused()`
  — the judgment of which rows *would* be safe to apply — did,
  unchanged.
- The demo's `tools/lib` path handling (`gd_lib.LIVE_GD_DIRS`,
  `SKIP_PARTS`, `func_starts`) is inlined into the package; the kit
  has no dependency on a game repo's tools tree.
