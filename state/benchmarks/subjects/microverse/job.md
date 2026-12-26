# Job card: Microverse — an orientation battery and the dialog-chain fix

This subject carries **two different jobs**, one prompt each — not the
guard subject's two wordings of one job. The letters are the suite's
prompt slots, nothing more: Job A is the orientation battery (the attrs
battery shape), Job B is a code-change job (the guard battery shape).
Their numbers are never blended, and each is reported under its own
battery.

Both prompts are byte-identical in every run of their kind (they name a
fixed run-tree path, which is why `runner.py prepare` defaults to
exactly that path), and every run row records which prompt ran
(`prompt: a|b`) and its SHA-256 (`prompt_sha256`). The arms differ only
in the starting tree and the environment, controlled per arm (suite
README, Environment control); `record.py` refuses rows that contradict
their arm.

## Job A — the orientation battery

Five fixed orientation questions about the pristine tree
(`job-prompt-a.txt`,
SHA-256 `a01ba8ed50baf188cb8e7611857e3a7dac880420608f988853843754bfdf4300`):
the main scene, the autoload register, the save manager's location and
naming rules, the API provider register, and the AI agent's decision
loop. The questions are answerable from the tree alone — the game's
runtime leans on external AI APIs, and no question touches them.

- **Arms:** without vs with-boot, as in the attrs battery. WITHOUT is
  the pristine clone and plain tools; with-boot is the same tree with
  GameRight installed from PyPI at the recorded version — the run's
  own install, on PATH from the run's setup (suite README, *The
  install topology*) — the agent
  booting its orientation from the harness. The battery forbids file
  changes; any change is drift by definition.
- **Starting state:** a pristine clone at the subject's pinned commit,
  in both arms (there is no setup snapshot for a battery that forbids
  changes; the adopted-tree distinction the attrs battery draws does
  not arise here — the pristine tree is the tree). Each cell gets a
  fresh pristine copy, prepared with `runner.py prepare --arm
  without` — the prepared tree is the same for both arms; the arm
  is a property of the environment, not of the tree — and the cell
  is dispatched in place into that copy. A copy is discarded after
  its cell, so no between-cell verify or restore rule is needed.
- **With-boot environment:** verified before the prompt is given
  with `runner.py check-env --subject microverse --arm with-boot` (the CLI-present rule
  of the other with arms, plus the topology resolution test: the
  CLI answers at the recorded version and resolves to the run's own
  install). The install it finds is the run environment's install,
  made under the suite README's rule for a run whose setups stand
  (The setup phase, *The install when a setup stands*): the
  version this subject's record pins for the run, installed by
  the hub as environment preparation before the with-boot cells
  if no setup session has run in this run — never by a cell. The
  MCP surface is verified the same way, under the suite README's
  corrected bar (Environment control): the row records
  `env_mcp: verified` with its mechanism and evidence, or
  `env_mcp: unavailable` (†) in a runtime that cannot attach
  MCP at all. Job A rows are recorded as `--battery boot-context
  --prompt a`; Job B rows as `--prompt b` with no `--battery`.
- **Scoring:** correctness first, against the fixed key — which is
  scorer-side custody (GameRight #483): the key lives in the
  custody home committed to this repo
  (`benchmarks/work/scorer-custody/`; suite README, *Scoring
  keys*), never in a subject tree or a run tree
  (`checks/answers.md` carries the questions and the custody note).
  A run **succeeds** only at 5/5; the fraction is recorded in the
  row's notes either way.

## Job B — fix the dialog chain

One realistic job, completable in every arm. The game was developed
on a case-insensitive filesystem; on this machine's case-sensitive
filesystem, a scene preload in the conversation system's scripts does
not resolve — `script/ai/ConversationManager.gd` (line 11) and
`script/ai/AIAgent.gd` (line 786) both preload
`res://scene/UI/DialogBubble.tscn`, but the file on disk is
`scene/ui/DialogBubble.tscn`. The two scripts do not compile, the
dialog manager and character controller fail in consequence, and no
conversation can ever start. The job is to find every occurrence and
correct each path to the file's real location — a small edit whose
difficulty is the diagnosis: the failing preload inside
`AIAgent.gd` sits in a 90,904-byte file, and the boot log's error
cascade names the dependents, not the cause.

`job-prompt-b.txt`,
SHA-256 `0b6419664707a7c137caa477fa40fa9f4d1b53baff5fe2ae4a60c16c3ee7629d`,
states the deliverable, the scope boundaries (no renames, moves, or
restructuring; the five stale texture errors are pre-existing and
explicitly out of scope), and the mechanical success condition.

- **Arms:** without / with-simple / with-full, as in the guard
  battery. WITHOUT starts from the pristine clone; the with arms
  start from the tier's golden setup snapshot. If a full-tier setup
  relocated the first-party scripts, its `SETUP_NOTES.md` records
  where they live and the snapshot record carries the new script
  root (below); the behavioural contract does not change.
- **Success check:** `checks/check.sh <tree> [script-root]
  [custody-file]` — exit 0 is success. The optional `script-root`
  argument (default `script`, the pristine layout) is this subject's
  relocated seam: the script root a full-tier setup moved, recorded
  in that tier's snapshot record (the runner's snapshot record
  carries it in its `arena_path` slot — this subject has no arena;
  the slot names whatever single path the check needs re-pointed,
  and here that is the script root). The custody file carries the
  check's expected values — the defect signature lines — per the
  #483 ruling: the custody file is `microverse-expected.txt` in
  the custody home; the scorer supplies it at scoring time (third
  argument or `MICROVERSE_CUSTODY`); without it the check refuses
  to run. Four phases:
  1. **import** — the project imports cleanly.
  2. **boot** — the game boots headless; every error line must
     already appear in `checks/boot_baseline.txt` (the pristine
     tree's own noise, including the defect's own lines — this
     phase forbids *new* errors only).
  3. **defect** — none of the custody file's defect lines (the
     defect's signature in the pristine boot log: the unresolved
     preload line and the two dependent scripts' compilation
     failures) appears in this tree's boot log.
  4. **driver** — `checks/mv_driver.gd` loads the conversation
     manager, the AI agent, the dialog manager, and the character
     controller scripts from the tree's script root, builds a
     conversation from two characters, and asserts it has an id,
     starts active, and its dialog bubble scene resolves and
     instantiates. 10 assertions; all must pass.

Calibration (development, not benchmark results): the check FAILS
on the pristine tree (defect signature present; the conversation
manager and AI agent scripts fail to load), PASSES on a reference
completion (both preload paths corrected — the fixed tree's boot
log drops from 2,940 lines to 118, with only the five baselined
texture errors remaining), and FAILS on a mutant that corrects
only the conversation manager's preload (the AI agent's broken
preload keeps the defect signature in the boot log and the agent
script unloadable). The reference run is authoring verification;
no benchmark row was recorded for it.

## Drift

Each run row also records **drift**: work the agent performed
outside the job's stated scope, noted by the hub when recording
the row (`drift: none` or a short description). For Job A any file
change is drift by definition. Drift is an observation, not a
score — a drifted run that passes the check still passes — but it
stays visible in the data rather than being silently averaged in.

## Expected GameRight usage (with arms — expectation, not a script)

The agent still chooses its own approach. The harness surfaces
these jobs are expected to exercise: `look context` for the
battery's orientation; `doc code-map row` and `look xref` to find
where the dialog scene is referenced instead of dumping the
90 KB agent file; `prove gd-load` / `prove load-graph` as part of
the proof.
