## The godot-qa kit

Folded into this distribution is `godot_qa`, the GDScript
hygiene kit — a top-level import package (stdlib-only, its
import name unchanged) carrying the checkers the prove group
bridges to:

- `gameright prove dupes` and `gameright prove unused` are thin
  CLI surfaces over the kit: duplicate-code detection and
  dead-code reporting for GDScript projects, imported lazily so
  a missing kit is a plain-words INFO, never a crash.
- `gameright prove extract` is the kit's gated extract flow: name
  a dupes cluster (by the key `prove dupes --gate` prints) and
  one receiving owner, and it rules on the proposal — the
  duplication measured and over the near-identical bar, no
  do-not-merge pair (`tools/data/do_not_merge.json`) spanned,
  the owner still under the floor with the moved code inside
  it. A cluster the allow file confesses is reported as
  resolved, not refused. The gate moves nothing; the moving
  stays the cutter's work.
- The kit's other half — formatting and style — is not folded
  in: gdtoolkit is the ecosystem's established kit, so it
  enters as a declared external program instead (issue #1005),
  and `gameright prove format` and `gameright prove style`
  stand over it, stated the way dupes and unused are:
  thin, read-only checks whose findings are the result.
  `prove format` runs gdformat's `--check` reading over the
  tree's scripts — a file it would reformat files as a
  finding, a file it cannot parse files as UNREADABLE with
  the parser's complaint, and no byte is ever written: there
  is no fixing form, because reformatting a tree is the
  author's act, run through gdformat itself. `prove style`
  carries gdlint's findings, each row naming the file, the
  line, the rule that fired and the program's words, judged
  under the tree's own `gdlintrc` where one stands. gdformat
  and gdlint are declared in this toolset's deps (see
  `prove deps` in [core.md](../core.md)): a machine without
  gdtoolkit gets the declared, not-installed state named as
  an INFO from either check — never a crash, never a
  silent pass.
- The kit also runs standalone (`python -m godot_qa`), and its
  checker registry, allow files, and project-layout
  configuration are documented in the
  [package README](../../packages/gameright-godot/README.md),
  which is the kit's home documentation.

## Unused-sweep chunks: `prove unused --paths` and `prove chunk-finish`

The demo's chunk flags on lint unused return on `gameright prove unused`,
for GDScript and Python alike:

- `--paths GLOB...` prints only the rows inside the chunk (a bare folder
  means everything under it) and saves the chunk view to
  `_logs/unused-funcs/unused-chunk.json`.
- `--baseline FILE` diffs the chunk's counts and rows against a chunk
  view saved earlier. A missing baseline fails plainly.
- `--plan-out FILE --chunk N` writes or replaces the chunk's marked plan
  block in FILE.

`--baseline` and `--plan-out` need `--paths`; `--plan-out` also needs
`--chunk N`.

`gameright prove chunk-finish` (the demo's check chunk-finish) finishes a
chunk: it runs the sweep, adds script-cap and gd-load when live GDScript
changed, file-cap when Python changed, and code-map check when scripts or
packages changed, then runs prove unless `--no-prove`. The changed set is
the diff from `--base` (default `origin/main`) plus untracked files. A
failing phase reruns once before it counts. With `--plan-out`, `--paths`
and `--chunk N`, the plan block is written only when every phase is
green. It never commits.
