# WhatDwellsBelow-tools

The rebuilt tooling for What Dwells Below.

The demo's tools grew up inside the game repo (now
[WhatDwellsBelow-demo](https://github.com/ViraXVespa/WhatDwellsBelow-demo)).
This repo is their rebuild: the same jobs — looking things up, proving
changes, taking shots, shipping builds, generating docs — reorganized into
one token-efficient command surface that the game repos share.

## Status

Foundation scaffold (0.1.0). The `wdb` CLI skeleton runs — five phase
groups, the command registry, the generators, and the contract kit — but
no real tool has been ported yet. Tooling still lives in the demo repo
until each tool is rebuilt here and validated against the demo as the
reference.

Run it from a checkout without installing:

```
PYTHONPATH=src python3 -m wdbtools          # list the phase groups
PYTHONPATH=src python3 -m wdbtools look about
```

or install it (`pip install -e .`) and use the `wdb` command. Tests:
`python3 -m unittest discover -s tests`.

## Adding a command

A command is defined **once**; every surface is generated from that
definition. To add one:

1. **Define it** in the registry. Built-ins live in
   `src/wdbtools/commands.py`; give the command a name, a phase group, a
   one-line help, its arguments (`Arg`), and a handler path
   (`"module:function"`).
2. **Write the handler.** It receives a context (`ctx.args` parsed
   arguments, `ctx.out` the contract reporter, `ctx.registry`) and
   returns `(status, result_fields)`. Write body lines through
   `ctx.out.line(...)` — the contract kit (`src/wdbtools/contract.py`)
   enforces the stdout budget, sends overflow to a log file, prints the
   `RESULT` line last, and maps the status to the exit code.
3. **Regenerate** the derived surfaces and commit them with your change:

   ```
   PYTHONPATH=src python3 -m wdbtools.generate
   ```

   This rewrites `generated/mcp_tools.json` (the MCP tool list) and
   `generated/catalog.md` (the command catalog).
   `python3 -m wdbtools.generate --check` fails if they are stale, and
   the test suite checks the same thing — a definition can never land
   without its surfaces.
4. **Test it**: handler behavior in `tests/`, in the style of the
   existing suites.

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
