# The Godot toolsets

Status: current plan
Read when: the Godot toolsets' design — what is Godot-shaped, where it lives, and why
Code: `packages/gameright-godot/`, `packages/gameright-godot-shot/` (code-map: `gameright-godot`, `godot look`, `godot prove`, `godot lint`, `godot ship`, `gameright-godot-shot`, `shot protocol`, `shot capture`, `shot flows`, `shot images`)

Two distributions carry everything Godot-shaped: `gameright-godot` (the toolset and the folded godot-qa kit) and `gameright-godot-shot` (the shot group). Both stand on gameright-core and register through core's federated `gameright.commands` entry point, exactly as a third-party toolset would; installing only gameright-core yields a working CLI without these groups.

## Core invariants

- **Groups split by shape, not by topic.** The look and prove groups divide into a generic half (engine-free, in their own packages) and a Godot half here; the lint writers and the ship group are Godot-shaped whole. A command lives in the package whose shape it has.
- **One Godot finder.** Every module that launches Godot — the gates, ship's export, shot's capture — resolves the binary through core's one deps-driven finder (`gameright.core.deps.find_program`, over the deps declaration's `[godot]` entry). No toolset grows its own resolver; what `gameright prove deps` reports is what the gates run.
- **External tools are declared, never Python dependencies.** A Godot 4 binary, Tesseract, gdtoolkit: each is an external dep in the owning toolset's deps fragments, reported by `prove deps`. A missing one degrades to a plain-words INFO naming it — never a crash, never a silent skip.
- **The tree declares; the tools read.** Scene vocabularies, flow files, smoke-flag patterns, code roots, bake pairs: a project states its own facts in its own data files (`tools/data/*.json`, `design/routes.yaml`), and the toolsets judge against the declaration. An undeclared name refuses in plain words before any launch.
- **Dependency direction is one-way.** The godot-qa kit imports nothing from the toolset or the registry — standard library only — and the toolset reaches it lazily, per command. The shot group stands on core alone and does not import imglib (see the shot-images record). Nothing reaches back.

## The parts, and where they live

- **The runtime gates and script-cap** — the prove group's Godot half: load, import, smoke, and warning checks executed inside the real project, plus the one batch gate that composes them. Their design stands in [godot-gates.md](godot-gates.md).
- **The lint writers** — the lint group entire: GDScript restructuring writers whose post-write verification runs the gates' load check, which is why the writers ship in this package. [godot-lint.md](godot-lint.md).
- **The look group's Godot third** — `look scenes`, `look facade`, `look scripts`: header-level reads of a Godot tree. The group's design, both halves together, stands in [look.md](look.md).
- **The ship group** — release exports for a Godot tree's declared target; Godot-shaped whole. Its design stands in [godot-ship.md](godot-ship.md); its manual stands at the godot-ship door (`docs/godot-ship.md`).
- **The godot-qa kit** — the folded hygiene kit: duplicate and dead-code checkers behind a registry and one Report grammar. [godot-qa-kit.md](godot-qa-kit.md).
- **The shot group** — screenshots as evidence: a protocol the game implements, a driver that launches it, and post-capture image work. The protocol's design stands first in [godot-shot-protocol.md](godot-shot-protocol.md).

## Jobs

| Job | Open |
|---|---|
| The shot protocol | [godot-shot-protocol.md](godot-shot-protocol.md) |
| Shot capture, flows, and record modes | [godot-shot-capture.md](godot-shot-capture.md) |
| Shot post-capture image work | [godot-shot-images.md](godot-shot-images.md) |
| The runtime gates and script-cap | [godot-gates.md](godot-gates.md) |
| The lint writers | [godot-lint.md](godot-lint.md) |
| The godot-qa kit | [godot-qa-kit.md](godot-qa-kit.md) |
| The ship group | [godot-ship.md](godot-ship.md) |
