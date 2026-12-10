# gameright-prove

The generic half of the prove toolset of [GameRight](../../README.md):
the engine-free static checks, extracted from the original
`wdbtools` package (GameRight reorganization, step 4). It stands on
[gameright-core](../gameright-core) and registers its commands through
core's federated `gameright.commands` entry point, exactly as a
third-party toolset would; installing only gameright-core yields a
working CLI without this group.

- `gameright.prove.prove` — the check batch: `gameright prove
  contracts` (every registered handler resolves, the CLI parser
  carries every command), `prove catalogs` (a tree's generated
  surfaces match the registry; its docs' `gameright ...` references
  name real commands — the group set is derived from the registry,
  not hardcoded), `prove load-graph` (routes.yaml vs the design docs
  it routes), `prove docs-size` (the doc size sweep), `prove
  file-cap` (the per-file-type size and duplicate-basename cap over
  the types a tree declares in design/routes.yaml — python and
  gdscript at 10,000 bytes by default), `prove
  selftests` (a target repo's own unittest suite and `--selftest`
  scripts), and `prove prove` itself — the diff-driven umbrella that
  picks the checks a change set needs and returns one verdict. The
  umbrella's selection is per-repo data where a tree declares it
  (issue #277): a `design/prove_rules.yaml` can disable a check,
  replace its trigger with `when` path patterns, retune the
  docs-size limit, and reclass its failures into the demo's
  drift / claim / stale classes, which a failing check's verdict
  line then carries; a tree without the file runs the built-in
  default ruleset with its long-standing behaviour. The
  builders are pure; the shared helpers live in
  `gameright.core.found`.
- `gameright prove deps` is not here — its definition and handler
  are gameright-core's (the deps machinery lives in core, like the
  changelog mechanics behind `doc changelog`).

The prove group is split across two distributions: its Godot half
— `prove script-cap`, the runtime gates (`gd-load`, `import`,
`smoke`, `warnscan`, `build`), and the godot-qa bridges (`dupes`,
`unused`) — ships in the Godot toolset's `gameright.godot.prove` /
`gameright.godot.gates` since step 5. The umbrella reaches the
Godot-side checks it selects (script-cap, and gd-load under
`--gates`) through a lazy, optional import of `gameright.godot`:
with the Godot toolset absent they degrade to a plain-words INFO,
never a crash and never a hard dependency of this package. Neither
half imports the other at module level; both stand on
gameright-core alone.
