# The project-lifecycle doors

Status: current plan  
Read when: the design of the doors that bring a project into the harness and carry it to release

Six doors span a project's life with the harness: its adoption, its setup for a game, its install on any engine, and its release. Their shared design: **each door is one act in the lifecycle, taken whole, with its record kept as data.**

## Adding a command: a section of the core manual, not a door

Adding a command is a procedure, not a door (GR #1647). It stands as a section of the core manual, the command surface of the tool a command extends: `docs/core/adding-a-command.md`, named by the core door's `adding-a-command` job. The procedure, taken whole: a command is defined once in its owning package, registered through the federation, and the generated surfaces (catalog, job index, MCP list) are generated from the definition at the merge, in landing order, and render at the Pages publish — never in-branch (the decoupling design). The parts the procedure touches stand under their own doors; the procedure itself is the sequence, and its design is that there is no second way to add a command — a command that bypasses the registry is invisible to every surface the registry feeds.

## Publishing

`docs/publishing.md` — the release act: the distributions to PyPI, at release time. Its design: release-form work (wheels, the wheelhouse, the package listing) lives in the release process, not on the PR board — a PR board that carries packaging checks taxes every change for an act that happens once per release. The publish legs verify the built set against the listing, and a set that does not install does not publish.

## Adopting and game-setup

`docs/adopting.md` and `docs/game-setup.md` — bringing an existing project, and setting up a game project, onto the harness. Their design: adoption is a recorded sequence (the setup record is data, kept in the tree), the starter lays the design/protocol system down in one run, and the boundary where DepthDriver's domain begins is stated in the game-setup door itself, so the harness's scope is a declared line rather than an assumption two tools share.

## Install and non-godot

`docs/install.md` and `docs/non-godot.md` — installing the metapackage or a single toolset, and the portable path on an engine other than Godot. Their design: the metapackage is pure (no code, no entry points), so install is the federation's act — what is installed is what serves; a partial install is a first-class shape, asked only for its own toolsets' deps and surfaces. The non-godot door states the seams: the harness is engine-portable with a generic core, and the Godot toolsets are the engine-specific layer, excludable like any other.

## Godot-ship

`docs/godot-ship.md` — the ship group: export targets, the web export, post-export stamping. Its design: a target is a declared export shape; the pages-hash stamps the exported build so a served build can be read against its source; adopting ship in a new game is the door's own job, so the export path is a carried form, not a per-game reinvention.
