# Subject: Microverse — the comprehensive case

- **Repo:** https://github.com/KsanaDock/Microverse
- **Pinned commit:** `7a061d41ed67825496588e39ca37b0b2b7465fb2`
  (2026-04-10, "删除.import文件" — deleting the .import files)
- **License:** MIT (verified from its LICENSE file at the pin)
- **Size at the pin:** ~37 MB clone, 4,407 files, 30 `.gd` files —
  every one of them the project's own (there is no vendored `addons/`
  tree).
- **GameRight version for trials:** 0.2.5 (expected pin — the line
  this subject's standing setups and goldens were produced on;
  the version actually installed is recorded in
  every result row).
- **Godot:** the project targets Godot 4.4 (`config/features`);
  trials use Godot 4.7.2. The pinned tree was verified to import
  (exit 0) and boot headless (exit 0) under 4.7.2 on 2026-12-13,
  before authoring proceeded.

Thanks to KsanaDock for publishing Microverse under MIT and thereby
making it available as this suite's main subject — the benchmark
needed a real, messy codebase, and this is one. The consolidated
credit stands in [docs/credits.md](../../../docs/credits.md).

**Why this repo, in one line:** it is the suite's one main
comprehensive subject for this run — a real, shipped AI-companion
office game that is messy in all three dimensions the full tier
claims to fix, at once. The project owner's ruling (2026-12-13):
"the main benchmark should really be able cover everything in one
go" — and, on why a messy subject is required at all, "Our
benchmarks should benchmark what they are supposed to benchmark."
The mess, measured at the pin:

- **Genuine oversize.** Six first-party scripts over the suite's
  10,000-byte cap: `script/ai/AIAgent.gd` at 90,904 bytes,
  `script/ui/GodUI.gd` at 39,242, `script/CharacterController.gd`
  at 17,765, `script/ai/ConversationManager.gd` at 12,034,
  `script/ai/DialogManager.gd` at 11,829, and
  `script/GameSaveManager.gd` at 10,735. The full tier's
  cap-compliance work on this subject is real: the largest file is
  nine times the cap.
- **Foreign layout.** Every script lives under `script/` (singular)
  or its subdirectories; zero of the 30 `.gd` files sit in the
  `scripts/` layout GameRight's code-map detection and
  `prove script-cap` assume.
- **Unmapped areas.** The project's real areas — the root scripts,
  `script/ai/` (with `background_story/` and `memory/`),
  `script/ui/`, `scene/` (characters, maps, prefab, ui), `asset/` —
  carry no design surfaces at all: no routes, no code map, nothing
  for an agent to orient by but the raw tree.

## Known seams (recorded, not smoothed over)

- **The DialogBubble case defect.** Two scripts preload
  `res://scene/UI/DialogBubble.tscn`; the file on disk is
  `scene/ui/DialogBubble.tscn`. On a case-sensitive filesystem the
  preload fails, `ConversationManager` and `AIAgent` do not
  compile, `DialogManager` and `CharacterController` fail in
  consequence, and the boot log carries the runtime cascades of
  characters spawning without their controller. This defect is
  Job B's subject (see `job.md`); it is recorded here as well
  because any setup or run on a case-sensitive machine meets it.
- **Stale texture load paths.** The pin commit deleted the
  project's `.import` files (the author's own
  `IMPORT_FILES_SOLUTION.md` documents why); five character scenes
  still carry baked `load_path`s to `.ctex` hashes the regenerated
  imports no longer produce, so booting prints five "Unable to
  open file" texture errors (Alice, Grace, Jack, Joe, Monica). The
  scenes fall back to their source PNGs and the game runs; the
  lines are part of the pristine boot baseline and are explicitly
  out of Job B's scope.
- **Orphan `.uid` files.** Four `.gd.uid` files
  (`CharacterStatusManager`, `DialogUI`, `ScenePerceptionManager`,
  `TaskManager`) have no `.gd` beside them and are referenced by
  nothing in the tree — residue a code map over this tree will
  meet and should not chase.
- **Boot noise.** The pristine tree boots headless with a fixed
  set of 12 normalized error lines (the two seams above plus
  their cascades), verified identical across two boots on
  2026-12-13. The check baselines against that set
  (`checks/boot_baseline.txt`) and forbids *new* errors.
- **External AI APIs.** The game's characters think through
  external LLM APIs (nine providers are registered in
  `script/ai/APIConfig.gd`). No job in this subject depends on
  them: the battery asks about the tree, and the fix is a path
  correction. Runs need no network and no API keys.
- **No shot protocol:** the game does not implement GameRight's
  `--gameright-shot-*` command-line protocol, so the shot tooling
  has nothing to drive here; screenshots are not part of this
  subject.

## The jobs

See `job.md`. In one line: an orientation battery over the tree
(Job A), and a bounded fix that makes the conversation/dialog
chain load on a case-sensitive filesystem (Job B).
