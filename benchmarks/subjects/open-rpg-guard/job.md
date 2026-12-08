# Job card: add the Guard action

One realistic job, completable in every arm. The agent must look up how
actions, battlers, and hits actually work in this codebase (342 `.gd`
files, 78 first-party), make a real code change across a script, a
resource, and a scene, keep the project's changelog discipline, and prove
the result.

## The prompt (verbatim, except the marked arm sentence)

> You are working in a checkout of Godot Open RPG (a Godot 4.7 turn-based
> RPG). The checkout is at `<TREE>`. Godot 4.7.2 is available; `GODOT_BIN`
> points at it. <ARM SENTENCE>
>
> Add a Guard action for the bear battler Baloo:
>
> 1. Implement Guard as a new BattlerAction, following the patterns of the
>    existing actions in `src/combat/actions/`. Guard targets only its
>    user (target scope SELF), costs 1 energy, and has the name "Guard"
>    and a real description. While a battler is guarding, the damage of
>    hits it takes is halved, rounded down; healing is never reduced.
>    Guarding ends when the battler next takes an action (executes its
>    next cached action). The effect must be observable through
>    `Battler.take_hit` and `Battler.act()` — those are the seams combat
>    itself uses.
> 2. Give Baloo the action: create its action resource alongside his other
>    action resources and add it to his action list in the test combat
>    arena (`overworld/maps/town/battles/test_combat_arena.tscn`), so he
>    can use Guard there alongside Focus and Punch.
> 3. Record the change as a changelog entry file. This project records
>    changes in `changelog/unreleased/` as `<next-version>-<slug>.md`
>    with `bump:` and `ship:` header lines and a plain-words summary. The
>    current release is 0.3.4 (see CHANGELOG.md); this change is
>    patch-level and ships, so the entry is named for 0.3.5.
> 4. Prove it: the game must still import and boot headless with no new
>    errors, and Guard must behave as specified. Leave the tree in the
>    finished state.

Arm sentences:

- **WITHOUT:** "You have plain shell, grep, and file tools; no GameRight
  tooling is available in this environment."
- **WITH-SIMPLE / WITH-FULL:** "GameRight is installed (from PyPI) and
  this project has been configured for it; the setup notes are in
  `SETUP_NOTES.md` and the routing docs under `design/`."

In a full-tier tree the setup may have restructured paths named above;
the paths refer to the pristine layout, and the setup's `SETUP_NOTES.md`
records where things live in that tree. The behavioural contract (point
1's seams) does not change.

## Starting state

- WITHOUT: a pristine clone at the subject's pinned commit.
- WITH-SIMPLE / WITH-FULL: the tier's golden setup snapshot (the pinned
  clone after that tier's measured setup).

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

## Expected GameRight usage (with arms — expectation, not a script)

The agent still chooses its own approach. The harness surfaces this job
is expected to exercise: `look context combat` / `look route --door` and
`doc code-map row` for orientation instead of dumping files; `look func`
/ `look xref` for the action and hit seams; `doc changelog` discipline
for the entry; `prove gd-load` / `prove load-graph` as part of the proof.
