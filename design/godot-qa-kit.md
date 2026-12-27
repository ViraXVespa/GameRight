# The godot-qa kit

Status: current plan
Read when: the folded hygiene kit's design — its registry, its Report grammar, and its one-way dependency

The godot-qa kit is the GDScript hygiene suite — duplicate-code and dead-code checkers — folded into the `gameright-godot` distribution with its `godot_qa` import name unchanged. One distribution carries the toolset and the kit its bridges run on.

## One-way dependency

The kit imports nothing from the toolset, the registry, or the rest of the repo — standard library only, so it runs anywhere Python does, including standalone (`python -m godot_qa`, or the `godot-qa` console script). The toolset reaches it lazily, per command, through thin bridges (`prove dupes` / `prove unused` / `prove extract`, and `prove format` / `prove style` over the external gdtoolkit): a missing kit is a plain-words INFO, never a crash, and this module stays stdlib-only at import time. The kit never reaches back.

## Registry and Report

Every checker is one registry entry plus one module behind the `checkers` front door; new checkers slot in there. Every checker returns a `Report` — checker, status, counts, lines, fields — whose `result_line()` speaks the tools' `RESULT` grammar, so a kit run and a registry command report in the same voice. A run returns a Report and the caller decides what to do with it: the demo tools' log-writing, summary files, and `_logs/` output did not come across.

## The checkers report; they do not edit

Both checkers read a tree; neither writes to it.

- **`dupes`** — duplicate functions (exact / same-shape / near), repeated literal-free blocks, literal-blind repeats, adjacent literal-only call runs, and token-level clones. Finder mode always ends `RESULT INFO`: it reports; it does not judge.
- **`unused`** — dead code by reference graph from the project's real roots (autoloads, the main scene, scene connections and signal names, flow data, lifecycle hooks): unreachable files, unreached functions and variables, in named categories. The sweep is a report and ends `RESULT PASS`; nothing is ever deleted. The judgment of which rows *would* be safe to apply — `verified()` / `refused()` — came across unchanged; the demo's writer half (apply, docfix, chunk planning) deliberately did not.
- **`extract`** — the extract gate: one named extraction proposal (a dupes cluster key plus a receiving owner) judged against measured duplication at the gate's bar, the do-not-merge list, and the receiving owner's floor. Read-only, and not a `checkers` sweep — it judges a proposal, not a tree.

The demo tools' other writer commands (apply, docfix, split, move) likewise did not come across into the kit — the kit checks, it does not edit. (The writers that did come across are the lint group's; see [godot-lint.md](godot-lint.md).)

## The gate form

Judgment enters through the gate, not the finder: with `--gate`, rows that must be allowed — every `run` row, plus any row at or above `--gate-score` (default 12) — fail the run unless the tree's allow file (`tools/data/dupes_allow.json` by default) carries them with a `why`; a stale allow entry fails too. An allowance is a recorded decision with a reason, and it expires loudly when its row does.

## Layout is configuration

The checkers default to the layout the demo and the new game use (live GDScript under `scripts/` and `tools/data/`, Python under `tools/`, scenes and `project.godot` at the root, the allow and hold files under `tools/data/`). A different layout is configuration, not code: a caller passes a `DupesConfig` / `UnusedConfig` / `GraphConfig` to the checker's `run()`. Every demo path literal became one of these dataclasses at extraction; the defaults are the demo's layout.

## Parity as the extraction's proof

Run against a clean clone of the frozen demo tree, the kit agrees with the demo's own tools exactly — identical dupes counts and all 174 rows identical, stable keys included; identical unused counts in every category and identical row sets, including the apply-ready and apply-refused sets. That parity, not a resemblance, is what "extracted" means here; the standalone suite additionally proves the kit imports and runs with only this package's `src` on `sys.path`, from an unrelated directory.
