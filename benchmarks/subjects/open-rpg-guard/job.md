# Job card: add the Guard action

One realistic job, completable in every arm. The agent must look up how
actions, battlers, and hits actually work in this codebase (342 `.gd`
files, 78 first-party), make a real code change across a script, a
resource, and a scene, keep the project's changelog discipline, and prove
the result.

## The prompt

The exact prompt is in **`job-prompt.txt`** beside this card, and it is
**byte-identical in every arm and every run** — the arms differ only in
the starting tree and the environment (the WITHOUT environment has no
`gameright` on PATH; the with-arm trees carry the setup's artifacts,
which the agent finds in the tree). The prompt names the fixed run-tree
path, which is why `runner.py prepare` defaults to exactly that path.

- SHA-256 of `job-prompt.txt`:
  `c93285590f41bf3147802c7e7ba2b54b7d08859ecf3924c7801350f7c65f631e`
- Every run result row records this hash (`prompt_sha256`). If the
  prompt is ever revised, the hash changes with it and rows stay
  attributable to the text that produced them.

The prompt follows the suite's anti-drift discipline: one concrete
deliverable, explicit in-scope and out-of-scope lists, and the
mechanical success condition stated in the prompt itself — no
open-ended wording that invites interpretation.

## Starting state

- WITHOUT: a pristine clone at the subject's pinned commit.
- WITH-SIMPLE / WITH-FULL: the tier's golden setup snapshot (the pinned
  clone after that tier's measured setup). If a full-tier setup
  restructured paths the prompt names, its `SETUP_NOTES.md` records
  where things live; the behavioural contract does not change.

## Success check

`checks/check.sh <tree> [arena-path]` — exit 0 is success. Four phases:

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
the prompt's stated scope, noted by the hub when recording the row
(`drift: none` or a short description). Drift is an observation, not a
score — a drifted run that passes the check still passes — but it stays
visible in the data (the summary lists drifted runs) instead of being
silently averaged in.

## Expected GameRight usage (with arms — expectation, not a script)

The agent still chooses its own approach. The harness surfaces this job
is expected to exercise: `look context combat` / `look route --door` and
`doc code-map row` for orientation instead of dumping files; `look func`
/ `look xref` for the action and hit seams; `doc changelog` discipline
for the entry; `prove gd-load` / `prove load-graph` as part of the proof.
