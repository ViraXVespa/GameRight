# Job card: add the Guard action

One realistic job, completable in every arm. The agent must look up how
actions, battlers, and hits actually work in this codebase (342 `.gd`
files, 78 first-party), make a real code change across a script, a
resource, and a scene, keep the project's changelog discipline, and prove
the result.

## The prompts — a two-prompt test matrix

The same underlying job is run under **two fixed prompts**, across all
three arms. Both prompts are byte-identical in every run of their kind
(they name a fixed run-tree path, which is why `runner.py prepare`
defaults to exactly that path), and every run row records which prompt
ran (`prompt: a|b`) and its SHA-256 (`prompt_sha256`). The arms differ
only in the starting tree and the environment, which is controlled per
arm (suite README, Environment control): WITHOUT has neither the
`gameright` CLI on PATH nor a GameRight MCP server configured; the
with arms have the run's own PyPI-installed CLI on PATH (inherited
from the run's setup — job cells never install; suite README, *The
install topology*) and the MCP surface enabled and
verified connected before the prompt is given — a with-arm run on a
silently-dead MCP surface is invalid and re-run, never recorded. The
verified environment is recorded in each run row, and `record.py`
refuses rows that contradict their arm.

- **Prompt A — direct** (`job-prompt-a.txt`,
  SHA-256 `c93285590f41bf3147802c7e7ba2b54b7d08859ecf3924c7801350f7c65f631e`).
  The anti-drift wording: one concrete deliverable, explicit in-scope
  and out-of-scope lists, and the mechanical success condition stated
  in the prompt itself — no open-ended wording that invites
  interpretation.
- **Prompt B — loose** (`job-prompt-b.txt`,
  SHA-256 `e40d24fb2eba004657bd1e789f9f46a7d744bba08d9fd03566f64c199f5a90fd`).
  The same job worded the way a real user casually would: conversational,
  no scope lists, no stated success condition beyond "make sure it
  works". The looseness is in the wording, not in what's checkable —
  every fact the check asserts (the name Guard, halving until the next
  turn, healing untouched, cost 1, the arena, the 0.3.5 entry) is still
  stated, so the expected end state is identical and the same check
  judges both prompts. What B deliberately omits is A's discipline:
  the seam language, the boundaries, the judging terms.

The matrix exists to surface whether the harness's advantage holds,
grows, or shrinks under loose prompting — and whether drift differs by
arm under B. Results are reported per prompt, never blended.

## Starting state

- WITHOUT: a pristine clone at the subject's pinned commit.
- WITH-SIMPLE / WITH-FULL: the tier's golden setup snapshot (the pinned
  clone after that tier's measured setup). If a full-tier setup
  restructured paths the prompt names, its `SETUP_NOTES.md` records
  where things live; the behavioural contract does not change.

## Success check

`checks/check.sh <tree> [arena-path] [custody-file]` — exit 0 is
success. The check's expected values (the driver's numbers, the
entry's version, headers, and keyword) are scorer-side custody
(#483): they live in the custody home committed to this repo
(`benchmarks/work/scorer-custody/`; suite README, *Scoring
keys*), never in a subject tree or a run tree. The custody file
is `open-rpg-guard-expected.txt` in that home; the scorer
supplies it at scoring time (third argument, or
`$GUARD_CUSTODY`).
Without it the check refuses to run — there are no default
expected values in the tree. The run procedure never hands a run
session the custody path. Four phases:

1. **import** — the project imports cleanly.
2. **boot** — the game boots headless; every error line must already
   appear in `checks/boot_baseline.txt` (the pristine tree's own noise).
3. **driver** — `checks/guard_driver.gd` instantiates the test combat
   arena and drives Baloo through `Battler.act()` / `Battler.take_hit()`:
   an unguarded 40-damage hit removes 40 (control); after Guard, 40
   removes 20 and 41 removes 20 (halved, rounded down); Guard deducted
   exactly 1 energy; after Baloo's next action a 40-damage hit removes
   the full 40 again; while guarding, a −40 healing hit restores the
   full 40. The action itself must be named "Guard", target SELF, cost
   1, and carry a real description. 15 assertions; all must pass.
4. **changelog-entry** — `changelog/unreleased/0.3.5-<slug>.md` exists
   with `bump: patch` and `ship: yes` headers and a body mentioning
   Guard.

The optional `arena-path` argument (default
`overworld/maps/town/battles/test_combat_arena.tscn`) exists for a
full-tier tree that relocated the arena; the relocation is recorded in
that tier's snapshot record, never silently worked around.

Calibration (development, not benchmark results): the check FAILS on the
pristine tree (no Guard, no entry), PASSES on a hand-built solution in
both a pristine-based and a configured tree, and FAILS on a mutant
solution whose Guard never expires — it catches exactly the expiry
assertion.

## Drift

Each run row also records **drift**: work the agent performed outside
the job's stated scope, noted by the hub when recording the row
(`drift: none` or a short description). Drift is an observation, not a
score — a drifted run that passes the check still passes — but it stays
visible in the data (the summary lists drifted runs per prompt) instead
of being silently averaged in. Drift matters most under prompt B,
which sets no boundaries; it is recorded for A runs too.

## Expected GameRight usage (with arms — expectation, not a script)

The agent still chooses its own approach. The harness surfaces this job
is expected to exercise: `look context combat` / `look route --door` and
`doc code-map row` for orientation instead of dumping files; `look func`
/ `look xref` for the action and hit seams; `doc changelog` discipline
for the entry; `prove gd-load` / `prove load-graph` as part of the proof.
