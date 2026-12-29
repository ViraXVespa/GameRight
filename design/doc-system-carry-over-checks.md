# The demo's checks and gates, set against the current machinery

Status: record
Read when: the carry-over inventory's first half — every check and gate the demo carried, and where each stands in the current machinery

This record is the first half of the design-docs carry-over inventory (GR #2556, 2026-12-29). Its ground: the demo's own tree (`WhatDwellsBelow-demo` @ `68a80160`) read at its check and gate surfaces, GR #2074's whole-harness inventory and the corrections standing on its face, and the current machinery's own group reads. Game content is excluded, as GR #2074's inventory excluded it. The second half — the design-doc carry-over gap, and the Design Inbox consumer's requirement — stands in [doc-system-carry-over.md](doc-system-carry-over.md).

## The verdict in one paragraph

Twenty-six check and gate surfaces enumerated. **Sixteen stand present** in the current machinery, most of them restored name-for-name into the prove group — several of the tool's own command descriptions say "restored from the demo's" in so many words. **Six stand carried in another form. Four stand deliberately not carried**, each on a cited ruling. **The missed set stands empty**: no demo check or gate stands without an equivalent and without a ruling. Two partial legs are named in their rows rather than smoothed (rows 3 and 7).

## check.py — the static checks

| # | Demo piece | Standing | Where it stands / the ruling |
|---|---|---|---|
| 1 | `script-cap` | present | `gameright prove script-cap` ([godot-gates.md](godot-gates.md)); the generic form stands as `prove file-cap` |
| 2 | `load-graph` | another form | Split: `prove`'s loadgraph judges the tree's load graph as declared; the demo's judgment (doc routing vs `design/routes.yaml`) stands in the doc routing checks — `doc roadmap` check, `doc code-map` check, and `doc new`'s load-graph finish |
| 3 | `tool-cli` | another form | Split: `prove contracts` (handlers resolve, the parser carries every command, ids and MCP names unique) and `prove catalogs`. Partial leg, named: its output-form legs (the RESULT grammar, the line budget) stand as protocol judged by specimens and as the budget checks (`bootcheck`, `file-cap`), not as one CLI-contract check |
| 4 | `tool-docs` | present | `prove catalogs`: generated surfaces against the registry, and docs' gameright references against the command list — the stale-refs leg inside it |
| 5 | `prove` (exploratory), with `bot_punch_list.py`'s scoped composition | another form | The prove selection machinery: `prove affected-tests`, `prove cases`, `prove coverage`, selection by reach; its drift leg stands as the diff-drift detector ([prove-static-checks.md](prove-static-checks.md)) |
| 6 | `load-audit` | present | `prove load-audit`, restored under the restoration (GR #1623's verification read); the static catalogue's `loadaudit` beside it |
| 7 | `docs-size` | present, one leg split | `prove docs-size` — its `--dupes` leg is the demo's doc signal-to-noise half, in the tool's own words. The `--boot` leg stands as `bootcheck`'s boot-budget judgment |
| 8 | `selftests` | present | `prove selftests`; the static catalogue's `selftests` beside it |
| 9 | `chunk-finish` | present | `prove chunk-finish` — "restored from the demo's check chunk-finish," in the tool's own words |

## gate.py — the Godot gates

| # | Demo piece | Standing | Where it stands |
|---|---|---|---|
| 10 | `build` | present | `prove build`: import + script-cap + load-graph + gd-load, one verdict |
| 11 | `gd-load` | present | `prove gd-load` |
| 12 | `import` | present | `prove import` |
| 13 | `smokes` | present | `prove smoke`, unified with `bot-smokes`: one surface, headless and display modes |
| 14 | `bot-smokes` | present | The same unification |
| 15 | `release` | present | `prove release` — "restored from the demo's gate release," in the tool's own words |
| 16 | `warnscan` | present | `prove warnscan`, its baseline diff form standing |

## lint.py — the check-forms

The lint front door's other four members (split, requal, move, blanks) are writers, not checks or gates; they stand in the lint group and stand outside this half's scope.

| # | Demo piece | Standing | Where it stands |
|---|---|---|---|
| 17 | `dupes` | present, moved group | `prove dupes` (the godot-qa kit; `--gate` against the allow file) |
| 18 | `unused` | present, moved group | `prove unused`, report only |
| 19 | `hostify` | present | `lint hostify` — "restored from the demo's lint hostify," in the tool's own words; GR #2080 carries the recipe side |

## The workflow gates

| # | Demo piece | Standing | Where it stands / the ruling |
|---|---|---|---|
| 20 | `selftests-nightly.yml` | another form | No nightly workflow stands; the board CI runs the suites per change and the PR watcher reads them |
| 21 | `bot-wake.yml` | not carried | Cut in the predecessor era (GR #2079, closed as a decision). The wake stands in the signal system's NOTIFY machinery, not in a workflow |
| 22 | `archive.yml` | not carried | The week/archive cadence it served stands refused — ship.py's not-ported list; GR #2074's remainder item 3, closed as a decision |
| 23 | `version.yml` | not carried as a form | Its cadence-tied stamping went with the refused cadence; version mechanics stand in `doc changelog` (numbers assigned at landing) and the release-tag workflow |
| 24 | `pages.yml` | another form | GameRight's pages workflow publishes the signaling page; the demo's published the game build and its changelog pages. The form carried, the subject the repo's own |

## gdhealth

| # | Demo piece | Standing | The ruling |
|---|---|---|---|
| 25 | The gdhealth set (`gdhealth.toml`'s thresholds and grouping judgment; `release.py graphs`) | not carried | The settled gdhealth exclusion: gdhealth is not part of GameRight (GR #2074's inventory names the exclusion settled). Its size-threshold leg stands answered by the file-cap and script-cap baselines; its grouping judgment by the code map's checks; the graphs job went with it |

## The stale-cmds leg

| # | Demo piece | Standing | Where it stands |
|---|---|---|---|
| 26 | `stale_cmds.py`, a leg of `tool-docs` | another form | GR #2074 left this piece's wiring unsettled; it settles at the demo file in this act: `check_tool_docs.py` imports and runs it over tracked docs, code, data and CI. Its judgment stands in the diff-stale detector and `prove catalogs`' reference checks |
