# WhatDwellsBelow-tools

The rebuilt tooling for What Dwells Below.

The demo's tools grew up inside the game repo (now
[WhatDwellsBelow-demo](https://github.com/ViraXVespa/WhatDwellsBelow-demo)).
This repo is their rebuild: the same jobs — looking things up, proving
changes, taking shots, shipping builds, generating docs — reorganized into
one token-efficient command surface that the game repos share.

## Status

Skeleton. The tools rebuild has not started; it follows the tools audit
and the settled plan in the split's plan of action. Tooling still lives in
the demo repo until each tool is rebuilt here and validated against the
demo as the reference.

## Shape (settled)

- **One `wdb` CLI** with phase groups, instead of the demo's many separate
  entry points.
- **The MCP surface is generated** from the same command definitions as
  the CLI — one definition, two surfaces, nothing documented twice.
- **Catalogs are generated**, not hand-maintained.
- This repo **versions independently** on plain semver with its own
  changelog. The Grok Build week system stays with the game repos.
- DepthDriver is a dependency the way it would be for any Godot project;
  the DepthDriver submodule pin belongs to each game repo, not here.
- The bug-report relay is production infrastructure for shipped builds
  and stays with the game repos, not here.
- Tools that prove universal to Godot games may be extracted later as
  standalone packages (first candidates: the image library and the
  tool-contract kit). Game-specific tools stay here.

See `CONVENTIONS.md` for the working conventions.
