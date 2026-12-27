# The lint writers

Status: current plan
Read when: the lint group's design — the GDScript restructuring writers, and why they live in the Godot package

The lint group is the house's writer half for GDScript hygiene: commands that restructure code rather than judge it. They fit no phase group — prove verifies and never mutates; doc writes documents, not code — so, following the media precedent, they form a small group of their own, registered the same way as everything else.

## Why the writers live here

The writers ship in `gameright-godot`, not in a generic package, because a split's post-write verification runs the gates' `gd-load`: the functional dependency and the code it depends on ship together. Placement follows the verification dependency, not the surface resemblance to the read-only lint reports — which are not here at all: dupes and unused live in the godot-qa kit (see [godot-qa-kit.md](godot-qa-kit.md)).

## The commands

- **`lint split <file> [--plan plan.json]`** — split a script into a facade plus helpers in its cluster folder (`<stem>/`, trimmed names): the plan maps helper key to the funcs, consts, and vars to move. Instance funcs move too, rewritten host-first; the facade keeps one-line delegates for public and externally-called funcs. Without `--plan`, the file's items are listed with sizes and outside callers — the plan is authored from evidence, not guessed.
- **`lint move`** — move or rename a facade cluster with `git mv` and rewrite every reference in one pass (exact `res://` paths).
- **`lint requal`** — requalify references after a move, with a `--check` form that judges without writing.
- **`lint blanks`** — blank-line hygiene over the tree.

`--root` is the tree to work in; for `split` and `requal` it defaults to the target file's project, found by walking up to `project.godot`.

## The refusal discipline

A writer that cannot complete its restructure refuses — and a refusal leaves the whole tree byte-for-byte unchanged. That property is the group's test discipline: every refusal case in the lint suite asserts the tree is untouched afterwards. A half-applied split is the failure mode the design exists to prevent; the plan-first form (list, then plan, then apply) keeps the judgment ahead of the mutation.
