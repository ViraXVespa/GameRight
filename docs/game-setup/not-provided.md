## Not provided — yet, or by design

- **No itch.io upload.** The ship group builds the itch
  target's verified upload unit (and the Pages target's web
  export and stamping); the upload itself is release-time
  browser work, deliberately — no tooling holds the itch
  account. See [godot-ship.md](../godot-ship.md).
- **No code graphs.** The published code graphs are
  game-specific: each game repo owns its own graph generation.
- **No bug-report relay.** The relay is production
  infrastructure for shipped builds and stays with the game
  repos.
- **The shot flows' live retest has run.** The shot toolset's
  capture/flow paths took their live end-to-end validation
  against the new WhatDwellsBelow game, which implements the
  `--gameright-shot-*` protocol from the start
  (WhatDwellsBelow PR #74, merged 2026-12-08): captures and
  flows passed there, and the scenes that game does not have
  are refused plainly by name. The frozen demo can still no
  longer be driven through GameRight (it parses only the old
  `--wdb-shot-*` flags), by the recorded trade in the
  toolset's package README.
- **Some demo analyses were not portable** and did not come
  across: the bake inputs/leak/roof/soles analyses (they read
  one game's own hub bake data) and movie's `--refs` two-ref
  comparison. The reusable patterns — the bake stamp check,
  the movie catalog — are in [godot-shot.md](../godot-shot.md).
