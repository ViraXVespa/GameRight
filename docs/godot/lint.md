## The lint group: `gameright lint <split|move|requal|blanks|about>`

The demo's `lint.py` writer commands — the code-hygiene tools that
restructure GDScript — rebuilt as registry commands. They fit no
phase group (prove verifies and never mutates; doc writes documents,
not code), so, following the media precedent, they have a group of
their own. The demo's read-only lint reports are not
here: dupes and unused live in the godot-qa kit folded into this
toolset (see the end of this page); hostify was not ported.

```
gameright lint split scripts/graphics/light_stamp.gd --plan plan.json --root ~/path/to/game-repo
gameright lint move --stem gear_board --from-dir scripts/ui --to-dir scripts/ui/gear_board --root ~/path/to/game-repo
gameright lint requal scripts/x.gd --check --root ~/path/to/game-repo
gameright lint blanks --root ~/path/to/game-repo
```

`--root` is the tree to work in; for `split` and `requal` it defaults
to the target file's project (found by walking up to project.godot).

- `split <file> [--plan plan.json]` — split a script into a facade
  plus helpers in its cluster folder (`<stem>/`, trimmed names): the
  plan maps helper key -> the funcs/consts/vars to move. Instance
  funcs move too, rewritten host-first (`host.` for facade members
  and Node builtins); the facade keeps one-line delegates for public
  and externally-called funcs. Without `--plan`, the file's items
  are listed with sizes and outside callers.
- `move` — move or rename a facade cluster (`--stem/--from-dir/
  --to-dir`, `--files`, `--plan`, or `--map` for exact renames) with
  `git mv` and rewrite every reference in one pass (exact `res://`
  and bare paths, plus bare old basenames for renames). `.uid`
  sidecars follow; `--wrapper` leaves a one-line wrapper at each old
  path; the run report lands in the tree's `_logs/move-cluster/`,
  readable by `gameright look summary move-cluster`.
- `requal <file>` — qualify names that moved to helper modules:
  bare uses become `Mod.name` (code only; comment/string matches are
  listed, `--all` rewrites them too; `--sym NAME=Mod` skips the auto
  lookup). `--check` also reports BAD-CALLER rows — callers of names
  the file defined at git HEAD and no longer defines.
- `blanks [--path P ...] [--ext md,py,gd]` — collapse consecutive
  blank lines to one. BOM and line endings are kept; blank runs
  inside triple-quoted strings and markdown fences are content and
  kept; changelogs and history files are skipped.

Safety, at the doc-patch bar and above: every refusal happens
before a byte is written (a bad plan, a destination that exists, a
move whose references would dangle — the residual scan runs on the
in-memory post-move tree, where the demo could only report after
moving). Writes are staged with rollback: if a write fails midway,
or a split's result fails the post-write `gd-load` compile check,
the originals are restored. `--dry-run` runs the full check
pipeline and writes nothing; no-op runs report `changed=0`.

## Advisory hostify scan: `gameright lint hostify`

Restored from the demo's `lint hostify`. It scans every live `.gd`
under the tree's code roots for the common hostify and `:=` pitfalls
(a local named `host` shadowing the host, inferred types from `load`,
facade or one-argument `get` calls, an unqualified `MOTION_MODE_*`, a
corrupted name, a trailing comma after `host`) and lists each hit by
file and line. It only reports: it ends INFO whatever it finds and
writes nothing. A tree with no live `.gd`, or a code-roots declaration
that cannot be read, says so plainly and scans nothing.

## Python outline and split: `gameright lint pysplit`

The Python counterpart of `lint split`, for planning a split without
reading the file body and for slicing it mechanically.

- `--outline FILE.py` lists every top-level unit: kind, key, line range,
  exact bytes and the same-file names it uses, with each class method
  under its class. It flags `__file__` / `.parents[` uses and any unit
  at or over the cap.
- `--plan PLAN.json` applies a plan (`{"file", "kind": "source"|"test",
  "pieces": {stem: [keys]}, "facade", "exports", "kit", "kit_names",
  "classes", "wrapper"}`). A source file becomes a package `x/` whose
  `__init__.py` re-exports every public name and every underscore name
  the repo imports, reads as an attribute, patches or the plan lists;
  a test file splits flat into the named `test_*` files plus an optional
  kit imported with `from <kit> import *`. A class split into mixins
  gets the mixins before its existing bases. Every piece is sliced by
  line range from the original, so comments and formatting survive. A
  script under `tools/` or `benchmarks/` keeps a thin wrapper at its
  original path (`"wrapper": false` turns that off). `--dry-run` renders
  and checks without writing; `--force` overwrites existing targets;
  `--cap` sets the byte cap (default 10000). Pieces still at or over
  the cap, unassigned units, cycles and pieces that would import their
  facade fail the run before anything is written.
- `--refs OLD_PATH` lists every tracked or untracked file still naming
  the old path or its dotted module form.

## The GDScript articles

The toolset carries the generalized GDScript articles
(`gameright.godot.articles`, data `gdscript-law.md`): indent,
the `:=` limits, typed signatures and collections, warning
hygiene, and placement in its general form — the demo's law
with its consumer-specific matter left behind. A consumer
project adopts them by declaration: the starter lays them
down as the project's `protocol/language-gdscript.md` when
the toolset stands installed, the articles as the doc's body
and the project's own configuration under its own head. A
project's own warning configuration and placement
instantiations stand apart from the articles and are never
graded against them.
