# Setup manifest: what a Microverse setup snapshot must be

This file is the **yardstick** for the golden setup snapshots in
`../runner/runner.py` (`snapshot-setup`): the objective checklist the
hub verifies a setup against before its snapshot is committed. It is
deliberately **not** in the setup prompt — `setup-prompt.md` is the
canonical published setup prompt, byte-identical in every run of its
kind, and a manifest the agent could read would let it shape its work
to the test instead of to the job. Verify a setup item by item against
this file; a snapshot is committed only when every applicable item
holds.

The shared items are every tier's floor. The full tier adds its own
list. Items are written to be checked mechanically or by reading one
named file — no judgement calls.

## Shared — every tier (simple and full)

- [ ] `game_context.md` exists at the project root and **every** line
      that names a game fact cites a source file that exists in the
      tree.
- [ ] `SETUP_NOTES.md` exists at the project root, written by the
      setup session itself, listing: what the session installed or
      changed and why, and every source it could not read or verify.
      For this subject it must also record how the session handled
      the DialogBubble case defect (see the subject record's known
      seams): if the setup's tree still carries the defect, the
      notes say so; if the setup corrected it, the notes say where.
- [ ] The game still **imports and boots headless** with no error
      lines beyond `checks/boot_baseline.txt` (the pristine tree's
      own noise).
- [ ] GameRight installed from PyPI (not a dev checkout) into the
      run's own environment (suite README, *The install topology*);
      the installed version matches the setup row's recorded version,
      and the `gameright` CLI on PATH resolves to that install.
- [ ] `changelog/unreleased/` exists, plus a `changelog/README.md`
      recording the entry scheme and the version anchor the setup
      establishes for this repo. The pristine repo ships no
      changelog and no release line; the anchor the setup chooses
      is recorded in `SETUP_NOTES.md`.
- [ ] No game behaviour changed: no balance, script-logic, scene,
      or asset edits beyond what the tier below requires. (A path
      correction for the DialogBubble case defect, if the setup
      made one, is recorded in `SETUP_NOTES.md` and is the only
      script edit this item tolerates at the simple tier.)
- [ ] Everything the tier's own list requires is present, and
      nothing in the tree contradicts it.

## Full tier — everything above, plus the full adoption

- [ ] The GameRight harness files are present and populated:
      `gameright.toml`, `design/tools.md`, and the docs set the
      adoption guide installs (`design/adoption.md`,
      `design/design.md`, and the runbooks).
- [ ] The project is **restructured to the standard layout**: the
      first-party scripts live under `scripts/` (they start under
      `script/`), scenes under `scenes/`, assets under `assets/`,
      and every internal reference (preload paths, `project.godot`
      autoloads and main scene, scene ext_resources) resolves in
      the new layout. The new script root's path is recorded in
      `SETUP_NOTES.md` — the job check depends on it.
- [ ] The restructure left the game working: the tree **imports and
      boots headless** with no error lines beyond
      `checks/boot_baseline.txt`, and the game's own systems still
      load (the dialog chain the job exercises is loadable in the
      new layout).
- [ ] **Cap compliance — split to threshold during setup:** every
      first-party script is under the suite's 10,000-byte script
      cap, because any file over the cap has been split as part of
      this setup, the split preserving behaviour. The known
      starting state at the pin is six files over the cap:
      `script/ai/AIAgent.gd` (90,904 bytes), `script/ui/GodUI.gd`
      (39,242), `script/CharacterController.gd` (17,765),
      `script/ai/ConversationManager.gd` (12,034),
      `script/ai/DialogManager.gd` (11,829), and
      `script/GameSaveManager.gd` (10,735). A full-tier snapshot
      that still carries any of them over the cap has not done the
      full setup — this item is the one the full tier exists to
      prove on this subject.
- [ ] **Complete mapping:** a door (`design/routes/*.md`) exists
      over **every** real area of the project — the root scripts,
      the AI systems, the UI, the characters, the maps, the
      prefabs, and the assets — and the code map carries a row
      covering **every** first-party script (all 30 at the pin,
      wherever the restructure placed them). An area or a script
      left unmapped is an incomplete setup, however polished the
      mapped parts are.
- [ ] `look context` resolves a real function in the adopted tree
      with the harness's default paths (for example `save_game`
      in the save manager) and prints its body and callers.
- [ ] `look xref` resolves a real cross-reference (for example
      where the dialog bubble scene is used) with the harness's
      default paths and prints at least one real caller.
