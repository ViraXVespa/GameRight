# Adding a command

Part of [GameRight](../README.md). How a command is added to a
toolset — the contributor guide. The working conventions are in
[CONVENTIONS.md](../CONVENTIONS.md).

A command is defined **once**; every surface is generated from that
definition. To add one:

1. **Define it** in its toolset's definitions module. Built-ins still
   in the root distribution live in `src/wdbtools/definitions/<group>.py`,
   whose `register(registry)` the root distribution plugs into core's
   federated registry through the `gameright.commands` entry point;
   a toolset in its own subpackage does exactly the same from there
   (the doc group's definitions live in `gameright.doc.definitions`,
   in `packages/gameright-doc`), and a third-party toolset does the
   same from its own distribution. Give the command a
   name, a phase group, a one-line help, its arguments (`Arg`), and a
   handler path (`"module:function"`).
2. **Write the handler.** It receives a context (`ctx.args` parsed
   arguments, `ctx.out` the contract reporter, `ctx.registry`) and
   returns `(status, result_fields)`. Write body lines through
   `ctx.out.line(...)` — the contract kit
   (`packages/gameright-core/src/gameright/core/contract.py`)
   enforces the stdout budget, sends overflow to a log file, prints the
   `RESULT` line last, and maps the status to the exit code.
3. **Regenerate** the derived surfaces and commit them with your change:

   ```
   PYTHONPATH=src:packages/gameright-core/src python3 -m gameright.core.generate
   ```

   This rewrites `generated/mcp_tools.json` (the MCP tool list) and
   `generated/catalog.md` (the command catalog).
   `python3 -m gameright.core.generate --check` fails if they are stale, and
   the test suite checks the same thing — a definition can never land
   without its surfaces.
4. **Test it**: handler behavior in `tests/`, in the style of the
   existing suites.
5. **Declare its external deps.** If the handler shells out to a
   program or imports a non-stdlib module, declare it in the same
   change, in the owning toolset's own `deps.toml` (the
   `data/deps.toml` bundled inside its package; core's is the
   repo-root `deps.toml`). A guard test scans each toolset's sources
   for subprocess call sites and fails the suite while a program a
   toolset invokes is undeclared in that toolset's manifest — deps
   are a requirement (see [Setup](setup.md)), never a surprise on
   someone else's machine.
