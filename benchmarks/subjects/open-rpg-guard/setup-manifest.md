# Setup manifest — the yardstick for a golden snapshot

This manifest is how the hub verifies that a setup snapshot is complete
before any job runs start from it. **It is never given to the setup
agent** — the setup agent works from the canonical published prompt
alone (see `setup-prompt.md`). A snapshot that fails this yardstick is
not a benchmark input; the setup is re-run or the gap is recorded as a
finding about the adoption path.

For both tiers, the snapshot tree must have:

- [ ] The game itself untouched in behaviour: it imports and boots
      headless with no error lines beyond `checks/boot_baseline.txt`.
- [ ] `SETUP_NOTES.md` at the tree root: what was configured, what was
      deliberately skipped and why, and any layout seams found.
- [ ] `design/routes.yaml` with doors over the project's real areas, and
      `gameright prove load-graph` passing on the tree.
- [ ] `design/code-map.md` covering the project's own scripts (vendored
      `addons/` excluded), with `gameright doc code-map row` resolving a
      real script path (e.g. `src/combat/battlers/battler.gd` in the
      pristine layout).
- [ ] Short design routing docs for the routed areas, grounded in the
      code as it stands.
- [ ] `changelog/unreleased/` plus a `changelog/README.md` recording the
      entry scheme and the version anchor for this repo (current line
      0.3.4 — see the heading seam in `subject.md`).
- [ ] `_logs/` present as the log-summary home.
- [ ] GameRight installed from PyPI (not a dev checkout); the installed
      version matches the setup row's recorded version.
- [ ] Anything the tier did *not* set up (e.g. shot configuration — this
      game has no shot protocol) is named in `SETUP_NOTES.md` with its
      reason, not silently absent.

Tier-specific:

- **simple** — no restructuring: the game's own layout (`src/`, its
  scene/resource paths) is exactly as pristine. Seams the kit assumes
  away (the `scripts/` layout) are recorded in `SETUP_NOTES.md`, not
  worked around.
- **full** — restructuring into GameRight's layout is in scope, per the
  adoption guide. Every relocated seam the job check depends on — above
  all the test combat arena's path — is recorded in the snapshot record
  (`runner.py snapshot-setup --arena-path ...`), and the game must still
  import and boot clean (above). A full setup that breaks the game is a
  failed setup, not a benchmark input.
