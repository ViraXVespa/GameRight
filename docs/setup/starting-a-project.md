## Starting a project: `setup starter`

Machine setup is half of it; a new project also needs the
design/protocol system the tools read, and `gameright setup
starter` lays it down in one run: the starting set — an
example setup, not a standard to conform to (an adopter
takes it, adapts it, or departs from it; the tree's own
`design/routes.yaml` declaration and the schema are what
govern) — the slim
`AGENTS.md` router section, the design index and first design
docs, the `design/routes.yaml` skeleton, the code map and
tunables starter surfaces, the core protocol docs, and
`design/prove_rules.yaml`, the prove umbrella's default
selection declared as the tree's own data — plus
whichever opt-in modules (`--module`) the project names; an
unselected module leaves no trace. Generated surfaces come
from their owning commands (`doc roadmap`, `doc task`,
`setup ci`), never static starter text, and the run finishes
passing the tree's own checks. The full
description is in [core.md](../core.md#gameright-setup-starter-the-designprotocol-system-laid-down);
[adopting.md](../adopting.md)'s step 4 walks the lay-down.

The starter's surfaces include the size caps — the file
types and limits `prove file-cap` enforces, and the
docs-size limit declared in `design/prove_rules.yaml`.
Those numbers exist so an agent can always read a file
whole: a floor to work down toward, not a ceiling to
renegotiate — when a file outgrows its cap the answer is
to cut the file, never to raise the number or the baseline
behind it. [prove.md](../prove.md) states the doctrine.

```
gameright setup starter                       # the starting set — the example
gameright setup starter --module graph --module worker --language python
gameright setup starter --scenario shared     # the coordination profile
gameright setup starter --scenario solo       # the lean core, skips recorded
```

`--language <name>` is its own opt-in flag, not a module:
each name lays down one language-law doc
(`protocol/language-<name>.md`) plus a routes gate for that
language, and the flag repeats. Pass it only for a language
the project wants a written law for — a Python project is
not expected to pass `--language python`, and nothing else
depends on it.

The starter's prerequisites are few, and they are all of
them: the target directory exists (an empty directory is the
clean case; run in it, or name it with `--root` — the same
run either way), and nothing else — no git repo, no engine
project, no prior GameRight state. Files already present that
differ from the starter's own are refused in plain words,
never overwritten (`--force` replaces deliberately, and
never reaches the create-once files). One presence is not a
difference: the project's own `.venv` is excluded from that
refusal — a target holding only `.venv` is still the clean
case. A
tree that already carries a design/protocol corpus is
refused toward `--classify`, the worksheet that precedes any
move on such a tree.
