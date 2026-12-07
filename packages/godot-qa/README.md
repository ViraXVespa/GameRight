# godot-qa

The GDScript hygiene kit: static checkers for a Godot project tree,
as a standalone Python package. **Zero dependencies** — standard
library only, so the kit runs anywhere Python does.

```python
from godot_qa import checkers
report = checkers.get("dupes").run("/path/to/project")
print(report.result_line())
```

| Module | What it does |
|---|---|
| `checkers` | The checker registry — the hygiene suite's front door. Each checker is one registry entry plus one module; new checkers (the rest of the demo lint suite, when extracted) slot in here. |
| `model` | `Report` (checker, status, counts, lines, fields) and the `Checker` protocol. Every checker returns a Report whose `result_line()` speaks the demo tools' `RESULT` grammar. |
| `dupes` | Duplicate-code detection: duplicate functions (exact / same-shape / near), repeated literal-free blocks, literal-blind repeats, adjacent literal-only call runs, and token-level clones. With `gate=True`, rows are checked against the tree's dupes allow file. |
| `dupes_gate` | The allow-file mechanics: which rows are gated, stale-entry detection. |
| `dupes_clone` | The token-stream clone detector (verbatim from the demo). |
| `unused` | Dead-code report: unreachable files and functions/variables nothing reaches, by reference graph from the project's real roots (autoloads, the main scene, scene connections and signal names, flow data, lifecycle hooks). Report only — nothing is ever deleted. |
| `graph` | The reference-graph builder `unused` stands on: declarations, calls, scene/text roots, reachability, the hold file. |
| `cli` | The standalone command line (`python -m godot_qa`, or the `godot-qa` console script). |

## Run it

```
pip install packages/godot-qa            # from the GameRight repo
python -m godot_qa dupes --root /path/to/project
python -m godot_qa unused --root /path/to/project
python -m godot_qa all --root /path/to/project
godot-qa dupes --root /path/to/project --gate
```

`dupes` finder mode always ends `RESULT INFO` (it reports; it does
not judge). With `--gate`, rows that must be allowed — every `run`
row, plus any row at or above `--gate-score` (default 12) — fail the
run unless the tree's allow file (`tools/data/dupes_allow.json` by
default) carries them with a `why`; a stale allow entry fails too.
`unused` ends `RESULT PASS`: the sweep is a report, and its counts
name every category (orphan_file, unused, shadowed, dead_chain,
unused_var, write_only_var, init_only_var, arity_mismatch,
debug_only, ambiguous, plus the decl/facade_auto legacy buckets and
the apply_ready/apply_refused split).

Both checkers read a tree; neither writes to it. The demo tools'
writer commands (apply, docfix, split, move) deliberately did **not**
come across — the kit checks, it does not edit.

## Project layouts

The checkers default to the layout the demo (and the new game) use:
live GDScript under `scripts/` and `tools/data/`, Python under
`tools/`, scenes and `project.godot` at the root, the dupes allow
file at `tools/data/dupes_allow.json`, the unused hold file at
`tools/data/unused_hold.json`. A different layout is configuration,
not code: pass a `DupesConfig` / `UnusedConfig` to the checkers'
`run()` (see the dataclasses in `dupes.py` and `unused.py`).

## The gameright surface

`gameright prove dupes` and `gameright prove unused` (in this repo's
`src/wdbtools`) are thin surfaces over this package: they import it
lazily, so the tools package stays stdlib-only, and a checkout
without godot-qa installed gets a plain-words INFO result naming the
install instead of a crash. The package is declared as the optional
`godot-qa` entry in the repo's `deps.toml`.

## Tests

```
pip install -e packages/godot-qa     # or PYTHONPATH=packages/godot-qa/src
python3 -m unittest discover -s packages/godot-qa/tests
```

- `test_dupes.py` — a fixture tree with planted duplicates: finder
  kinds, stable row keys, the min-lines filter, and the gate
  (fail → allow → pass → stale entry fails).
- `test_unused.py` — a fixture Godot project with planted dead code:
  orphan file, dead function, scene-rooted and virtual functions
  staying unreported, the hold file refusing (not hiding) a function.
- `test_checkers.py` — the registry and the Report shape.
- `test_standalone.py` — subprocess proof that the package imports
  and runs with only itself on `sys.path`, from an unrelated
  directory, with no `wdbtools` anywhere.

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
untracked files; the comparison above is same-tree, clone vs clone.)

## Provenance and licence

Extracted from the WhatDwellsBelow demo's `tools/lib/lint/` (the
frozen WhatDwellsBelow-demo repo) — same author and owner (Vira
X. Vespa), MIT licence, same as this repo. The demo keeps its copies,
untouched; this package is the copy that moves. Extraction followed
the tools audit, which slated the lint hygiene suite (dupes/unused
first) for this standalone godot-qa kit; prove batches 1–2 deferred
the two checkers to it on that basis.

What the extraction changed, deliberately:

- Every demo path literal became configuration (`DupesConfig`,
  `GraphConfig`, `UnusedConfig`); the defaults are the demo's layout.
- The demo tools' log-writing, summary files and `_logs/` output are
  gone: a run returns a `Report` and the caller decides what to do
  with it.
- The writer half of the demo's unused tool (apply / docfix / chunk
  planning) did not come across. `verified()` / `refused()` — the
  judgment of which rows *would* be safe to apply — did, unchanged.
- The demo's `tools/lib` path handling (`gd_lib.LIVE_GD_DIRS`,
  `SKIP_PARTS`, `func_starts`) is inlined into the package; the kit
  has no dependency on a game repo's tools tree.

## Layout

One of this repo's `packages/` extractions (see `packages/README.md`):
own `pyproject.toml`, README and tests, importable without the
`gameright` CLI. The checker registry in `checkers.py` is where the rest of the
hygiene suite lands when it is extracted.
