# gameright-core

The core of [GameRight](../../README.md): the machinery every
GameRight toolset stands on, extracted from the original `wdbtools`
package (GameRight reorganization, step 2). Stdlib-only.

- `gameright.core.registry` — the define-once command registry: every
  command is defined exactly once, and the CLI parser, the MCP tool
  list, and the catalog are all generated from the definitions.
- `gameright.core.contract` — the tool contract kit: bounded stdout,
  the machine-readable `RESULT` line, and the exit-code convention
  every GameRight command talks to its caller with.
- `gameright.core.generate` — renders the MCP tool list and the
  catalog from the registry (`python -m gameright.core.generate`,
  `--check` fails if a committed surface is stale).
- `gameright.core.cli` — the argparse CLI built from the registry.
  It names no command itself; groups, commands, and arguments all
  come from the registry.
- `gameright.core.deps` — the external-dependency manifest reader
  behind `prove deps`: external programs and Python modules are
  declared once (the repo root's `deps.toml`) and checked in plain
  words.
- `gameright.core.changelog` — the changelog mechanics (entry check,
  next-version derivation, release assembly) that this repo — and
  the game repos that adopt the same scheme — run.

The built-in command *definitions* still live in `wdbtools.commands`
for now; the registry loads them lazily, and the federated-registry
step of the reorganization moves definitions into the subpackages.

Install from a checkout of the GameRight repo:

```
pip install ./packages/gameright-core
```

Tests live in `tests/` and run with the repo's suite:

```
python3 -m unittest discover -s packages/gameright-core/tests
```
