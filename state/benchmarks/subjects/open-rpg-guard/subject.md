# Subject: Godot Open RPG — the Guard job

- **Repo:** https://github.com/gdquest-demos/godot-open-rpg
- **Pinned commit:** `d59f2f71bc046ac53239a4e590861269e7100a36`
  (2026-10-13, "Merge pull request #241 from food-please/main")
- **License:** MIT
- **Size at the pin:** ~43 MB clone, ~1,950 files, 342 `.gd` files of which
  78 are the project's own (the rest are the vendored Dialogic addon).
- **GameRight version for trials:** 0.1.1 for the first trials (the
  release that carries the canonical adoption prompt). The standing
  goldens were produced by the recorded setups at 0.1.6 (simple tier)
  and 0.2.5 (full tier) — the results summary's setup lines for this
  subject are the record — and cells start from them (suite README,
  *The setup phase*: a setup stands). A re-setup is a new measurement
  at the current published line: the canonical prompt is sourced
  at that line's release tag, and its SHA-256 is recorded in
  setup-prompt.md alongside the earlier lines' hashes when the
  first setup row on the line is recorded. The version actually
  installed is recorded in every result row.
- **Godot:** the repo's README requires Godot 4.7.2 or newer; trials use
  Godot 4.7.2.

**Why this repo, in one line:** a complete, playable, GDQuest-published
turn-based RPG (3.1k stars, MIT) with a real combat codebase an agent must
genuinely navigate — small enough to clone in seconds, unrelated to
WhatDwellsBelow, and pinned so every arm faces identical state.

## Known seams (recorded, not smoothed over)

- **Code layout:** the game's code lives under `src/`, not the `scripts/`
  layout GameRight's code-map UNMAPPED detection and `prove script-cap`
  assume. Those two checks are vacuous on this tree; the code map still
  serves lookups with the real `src/` paths. A full-tier adoption may
  restructure this — the check's arena path is a parameter (see job.md)
  precisely so a relocated seam can be recorded rather than hidden.
- **Changelog headings:** this repo's `CHANGELOG.md` uses `v`-prefixed
  headings (`## v0.3.4 ...`), which GameRight's `doc changelog next`
  derivation does not read, and the repo's git tags sit on an older line
  (the max tag stands on a different line from the changelog's current 0.3.4 line). The job therefore
  states the version facts outright (current release 0.3.4, patch entry
  named for 0.3.5) and the adopted changelog README records the anchor.
  Both arms work from the same stated facts.
- **Boot noise:** the pristine tree boots headless with a small, fixed set
  of error lines (Dialogic autoload noise plus a resources-in-use line).
  The check baselines against that set (`checks/boot_baseline.txt`) and
  forbids *new* errors; it never demands silence the pristine tree itself
  doesn't have.
- **No shot protocol:** the game does not implement GameRight's
  `--gameright-shot-*` command-line protocol, so the shot tooling has
  nothing to drive here; screenshots are not part of this subject.

## The job

See `job.md`. In one line: add a Guard combat action for Baloo (halves
damage taken until he next acts, costs 1 energy), wired into the test
combat arena, with a changelog entry, and prove it behaviourally.
