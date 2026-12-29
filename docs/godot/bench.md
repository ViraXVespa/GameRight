# The bench machinery — declared subjects, one machinery

Status: current
Read when: performance benches, bench declarations, baselines

Part of [the Godot toolset](../godot.md). Issue #1360 carried
the demo perf door's shared machinery into the harness: the
declaration form, the bench-environment contract, sampling
and reduction, the baseline schema and comparison discipline,
the report form, and the frame / web / desktop / hitch / load
/ bars forms. The subjects — a game's own walks, its flows'
measured things, its baselines — stay in the consumer tree,
declared as data. Nothing here certifies a product benchmark:
the machinery's specimens prove the machinery, and a bench
result publishes only when it is accurate and proved, on the
terms of the tree that ran it.

## The declaration form

One JSON file in the consumer tree declares every subject:
`tools/data/bench.json` by default (`--decl` overrides). A
tree with no declaration, or a subject the declaration does
not name, is refused in plain words — the machinery guesses
nothing about a tree it was not told.

- `machine` — the record's machine identity (see the env
  contract below); `hitch_path` — the hitch sink's intake
  path (default `/hitch`); `shell` — the web shell's own
  names: `boot_id` (the boot overlay's element id) and
  `music_global` (the page global naming the music context).
- `subjects` — frame subjects: `flag` (the game's own bench
  flag), `args`, `query` (the web leg's URL query),
  `timeout_sec`, `split_keys` (the subject's further per-key
  splits for the reduction's median lines), `web_export`
  (`preset`, `debug`) for the web leg.
- `flows` — web flows in the demo's form: `steps` (phase,
  wait, settle, key, hold, click, eval, waitplay, waitfor,
  shot, cpu, audio_reset), `query`, `boot` (prepend the shared
  `_boot` steps), `assert` (per-metric maxima — a breach
  always fails), `assert_phase`, `playtest`, `marks_only`,
  `audio`, `mbps`, `expect_change` shot pairs, `play_expect`
  (fields the play result must read exactly) and
  `play_limits` (per-field min/max bounds).
- `desktop` — `builds` (name → `preset`, `binary`,
  `export_flag`), `phases` (name, `sec`, `before` / `during`
  key scripts of wait / key / hold steps, `load` naming the
  load a phase's entry measures), and `record`, the markdown
  file `--write-md` appends the phase table to.
- `bars` — the shell's element ids (`fill_id`, `track_id`,
  `pct_id`, `status_id`, `boot_id`), the `trace` console
  prefix, and the `boot_query`.
- `loads` — timing legs: `flag`, `title`, `timeout_sec`.

## The environment contract

Every record carries one `env:` line (machine, cpu, gpu,
ram_gb, os, browser, godot, renderer, vsync, cap, res,
headless). An unknown field prints `unknown`, never a guess.
Records compare only within the same `machine=`: a
cross-machine comparison is not valid. The machine term is
the declaration's `machine`, else `$BENCH_MACHINE`, else the
host name.

## The forms

- `gameright bench frame <subject> [--leg desktop|web]` —
  the subject's own bench flag runs; its hitch rows are read
  back and reduced (the present line, shape classification
  against the refresh interval, sustained clusters, per-key
  medians, the slowest hitches) and judged by the fps bar
  (99% of frames at pace). The desktop leg runs the game
  windowed on a fresh user dir; the web leg serves the
  declared export through the hitch sink into a headed
  browser at device pixels, with the browser's frame cap and
  GPU vsync kept on — the uncap flags are refused in this
  form, because they drop present back-pressure.
- `gameright bench web [flows] [--diff F] [--save-baseline F]
  [--strict] [--repeat N] [--release-ref]` — the advisory
  web form: declared flows replay headless (this form uncaps
  on purpose; it measures load and phase behaviour, not
  presentation), each run writing its report JSON. Advisory
  by default; a flow `assert` breach always fails, and
  `--strict` fails a WORSE diff or a STUCK shot pair.
- `gameright bench desktop [builds] [--runs N] [--export]
  [--write-md]` — exported builds driven from outside the
  game under Xvfb: declared phases walked with OS-level
  keys, per-phase mean and worst 1-second mspf from the
  engine's `--print-fps`, medians across runs, load seconds
  derived as the first sample within 25% of the next phase's
  median. A comparison instrument, not a gate.
- `gameright bench load <leg>` — the leg's flag runs
  headless; its `LOAD:` lines (total_ms, ok, per-mark times)
  are read, the slowest marks named. Fails on a timeout, a
  non-zero exit, script errors, or a missing total/ok.
- `gameright bench bars [--site D] [--mbps R]` — the shell's
  landing bar and the game's loader bar sampled every 40 ms,
  cold (throttled, cache empty) then cached on one profile;
  flags a 100% label over a fill under 99%, a fill going
  backwards, and a frozen gap over 0.6 s. The JSON record
  always stands; the PNG chart stands where Pillow does.

## Sampling, reduction, baselines

Frame rows are JSONL (`ev`: bench / hitch / hb); the
reduction reads the latest bench generation only, classifies
each hitch against the refresh interval (edge at the
interval, stutter at two or more, spike at 100 ms or more;
paused and bar rows set aside), finds sustained clusters of
four or more, and takes the median line per split key. The
report form assembles title, rows path, present line, HB
lines, slow shape, slowest hitches; the run's outputs stand
under the tree's `_logs/<job>/`.

The baseline is the web run's report document (`mode`,
`env`, `build_id`, `site`, `chrome`, `viewport`, `flows`).
Comparison reads the per-metric threshold table — each
metric a direction, a max-worse percent, and a minimum
absolute change; a metric worse past both is WORSE;
`--max-worse-pct` overrides every percentage. An INVALID run
(the health form: structural checks in code, the subject's
field thresholds from its declaration) is never saved into a
baseline; `--save-baseline` merges flows into the standing
file. Release and debug baselines never mix: the comparison
reads the baseline's own `mode` field and refuses a
cross-mode diff on the record itself.

## What did not carry

The demo's subjects stay the demo's: the hub, dungeon and
sweep walks and their seeds (declarations now), the sweep's
cold/warm pair lines (that subject's own report), the
playtest curve, the dungeon map smoke, the layer-isolation
variants (they ride the declaration's query field), the demo
box's window-raising, and its machine naming's special case.
The demo's fixed per-system split-key list became the
declaration's `split_keys`; the machinery carries the timing
keys every row shape shares.
