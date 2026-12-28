# Adding a command

Part of [GameRight](../../README.md). How a command is added to a
toolset — the contributor guide. The working conventions are in
[CONVENTIONS.md](../../CONVENTIONS.md).

A command is defined **once**; every surface is generated from that
definition. To add one:

1. **Define it** in its toolset's definitions module. Every built-in
   toolset lives in its own distribution under `packages/` (the root
   `gameright` distribution is a pure metapackage and carries no
   commands), and each plugs its `register(registry)` into core's
   federated registry through the `gameright.commands` entry point
   (the doc group's definitions live in `gameright.doc.definitions`,
   in `packages/gameright-doc`), and a third-party toolset does the
   same from its own distribution. Give the command a
   name, a phase group, a one-line help, its arguments (`Arg`), and a
   handler path (`"module:function"`).
2. **Write the handler.** It receives a context (`ctx.args` parsed
   arguments, `ctx.out` the contract reporter, `ctx.registry`) and
   returns `(status, result_fields)`. Write body lines through
   `ctx.out.line(...)` — the contract kit
   (`packages/gameright-core/src/gameright/core/contract/` package)
   enforces the stdout budget, sends overflow to a log file, prints the
   `RESULT` line last, and maps the status to the exit code.
3. **Do not commit the derived surfaces.** `generated/mcp_tools.json`
   (the MCP tool list), `generated/catalog.md` (the command
   catalog) and `generated/jobs.md` (the job index: one row per
   command — the command, the first sentence of its help, its
   group) are derived from the registry — they carry no decisions,
   so no PR carries them as authored content and no gate judges
   their byte-freshness on the PR (issue #732). One structural
   exception: `prove catalogs` fails when a command has no
   job-index row or a row names no command (issue #1811) — the
   row comes from the definition itself, so a command change
   carries its row by regenerating. The landing machinery
   regenerates the surfaces from the landed tree's own code: the
   auto-render after every landing, and the reconcile act when a
   landing conflicts on them. To read the surfaces your change
   produces while you work, regenerate them locally —

   ```
   PYTHONPATH=packages/gameright-core/src python3 -m gameright.core.generate
   ```

   — and leave the regenerated files out of your commit.
   `python3 -m gameright.core.generate --check` reads whether a
   tree's committed copies match its registry; that is how the
   landing machinery verifies its own regeneration.
4. **Test it**: handler behavior in `tests/`, in the style of the
   existing suites.
5. **Declare its external deps.** If the handler shells out to a
   program or imports a non-stdlib module, declare it in the same
   change, in the owning toolset's own deps fragment set (the
   `data/deps/` fragments bundled inside its package; core's is
   the repo-root `deps/` set). A guard test scans each toolset's sources
   for subprocess call sites and fails the suite while a program a
   toolset invokes is undeclared in that toolset's manifest — deps
   are a requirement (see [Setup](../setup.md)), never a surprise on
   someone else's machine.
6. **Frame it and declare its posture.** Add the command's own
   framing fragment at `tools/showcase/framing/<command id>.json`
   (what it produces), or the showcase check fails. Declare the
   command's posture on its definition, in the same module: `access=`
   (the MCP door's rule — `"read"`, `"write"`, or a predicate over the
   call's arguments, written with the `flag`/`value` helpers) and, for
   an acting command, `posture=` (its read form or stand-down under
   the read-only posture, in `registry.posture`'s forms). If the
   command writes only under some argument, its posture entry carries
   the specimen pair (`specimens=`): one call that writes and one that
   reads. A command with no declaration is unclassified, and the
   classification pins name it — the declaration is not optional.
