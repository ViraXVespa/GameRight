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
- [ ] GameRight installed from PyPI (not a dev checkout) into the
      run's own environment (suite README, *The install topology*);
      the installed version matches the setup row's recorded version,
      and the `gameright` CLI on PATH resolves to that install.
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
- [ ] **Full script and design organization** (the adoption guide's
      full tier, per the project owner's ruling of 2026-12-08: a
      partial configuration is not a full configuration). First-party
      scripts live under `scripts/` — the layout the tools verify
      against — and design docs in their `design/` homes. A snapshot
      whose scripts still sit in a foreign layout (`src/` or any other)
      is a partial configuration and fails this yardstick, however
      complete its docs, routes, and code map are; leaving the layout
      as a recorded open decision is the partial outcome, not a way
      past this item.
- [ ] `gameright doc code-map check` passes **non-vacuously**: its
      live-file universe (`.gd` files under `scripts/` +
      `tools/data/`) actually contains the project's scripts. Verified
      from the tree, not from the PASS alone — the code map's rows
      name `scripts/` paths for the project's own scripts (contrast
      the shared item above, whose example path sits in the pristine
      layout because the simple tier keeps it).
- [ ] **Complete door/job-area mapping** (the project owner's
      clarification of 2026-12-13: "Mapping out all of the door/job
      areas should be a part of that, too. It's not Full if it doesn't
      do the full setup."). At this tier the shared items above are
      judged for completeness: `design/routes.yaml` carries a door
      over **every** real area of the project, and `design/code-map.md`
      carries a row covering **every** first-party script. All of the
      project's real areas, not a subset: a real area with no door, or
      a first-party script under no row, fails this yardstick.
- [ ] `gameright prove script-cap` runs against the real layout and
      passes clean: no layout strays (no script is reported stray for
      living outside `scripts/`), no duplicate basenames, and **no
      oversize files**. Size-cap compliance is part of the setup, per
      the same 2026-12-13 clarification — the yardstick read as always
      intended, not a change: a first-party file over its cap is split
      to threshold during the setup, so the snapshot carries none. An
      oversize file left standing in the snapshot, however it is
      recorded, is a yardstick failure, not a finding.
- [ ] `gameright look xref` resolves a real function with default
      paths — no `--path` override pointing at a former layout.
