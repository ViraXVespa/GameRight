## The docs-size and file-cap checks

- `docs-size` — the doc size sweep: the root's Markdown, every
  Markdown file under the layout's documentation folders
  (`design/`, `protocol/`, `state/`, `docs/`), and the skill docs
  at or over `--limit` bytes (default 8000), largest first;
  `--all` lists everything. A listing, so its result is INFO. Where
  the tree's prove ruleset declares `tiers` for docs-size (below),
  the umbrella and `status bot-status` run it as a budget instead:
  each doc is judged under the first declared tier whose path
  patterns claim it, at that tier's limit, and the check FAILs
  while any doc stands over its budget — each listed row names
  the tier it was judged under. With `--dupes`, docs-size runs
  the repeated-sentence sweep over the same doc set instead
  (the demo's doc signal-to-noise half): sentences of
  `--min-chars` or more normalized characters (default 60)
  standing in two or more docs, each a candidate for one
  canonical home with pointers elsewhere. Sameness is the
  demo's normalization — lowercase, non-alphanumerics to single
  spaces — over prose with fenced code blocks blanked out. A
  repeat confessed in `design/doc-dupes-allow.json` (a JSON
  list of `{"sentence", "why"}` entries; `--allow` names
  another file) stands resolved as INFO with its why quoted;
  an unconfessed repeat FAILs, and so does an allow entry
  naming a sentence no longer repeated — the file is the exact
  list of kept confessions.
- `file-cap` — the per-file-type size cap (issue #101): every file
  of each configured type under the tree's code roots is capped at
  its type's limit, and duplicate basenames within a type fail —
  in the scope the type declares. The types are the tree's to
  declare, as a `file_types` section in `design/routes.yaml` — a
  type name, its extensions, its own limit, and optionally its
  dupe rule:

  ```yaml
  file_types:
    python:
      extensions: [.py]
      limit: 10000
    gdscript:
      extensions: [.gd]
      limit: 12000
  ```

  Undeclared, the defaults are python (`.py`) and gdscript
  (`.gd`) at 10,000 bytes each — 10 KB is the default for any
  type, and a declared type with no `limit` gets it too;
  declaring `file_types` replaces the default set wholesale.

  The cap carries a doctrine (issue #395): its purpose is
  agent ingestion. In Vira's words: 'It's to ensure documents
  stay under a size threshold that's easy for agents to
  ingest.' 'It's not to catch unexplained growth.' A file
  stays small enough for an agent to read whole — the
  10,000-byte default is that threshold, the demo BOT.md's
  ship floor — and the numbers move one way only: baselines
  ratchet down toward the floor, never up, and a file over
  its cap is answered by cutting the file, at zero assertion
  or functionality loss, never by raising the limit to fit
  it.

  What to *do* about a file the cap names is the bundled
  agent skill's subject: `gameright doc skills
  oversized-files` — whole-function moves behind a facade,
  no behaviour change, proved before and after
  ([skills.md](../skills.md)).

  Under each type's cap sits the sweep band (issue #278, the
  demo's second tier): a file at or over the type's band floor
  and under its cap is listed as a `BAND` row — working
  pressure for a size sweep, never a failure, so the verdict
  stands exactly as it would without the band. A type declares
  its band floor with `band:`; undeclared, the floor is half
  the type's limit (the demo's 5,000 under the 10,000 floor),
  and a `--limit` override moves a derived band with it. A
  band at or over the type's limit names no files and is
  refused as a malformed declaration. Consumers — `status
  bot-status`'s size-sweep headline among them — read the
  band from these rows rather than recomputing it.

  The duplicate-basename rule counts in a per-type scope (issue
  #165), because what a shared basename *means* depends on how
  the language resolves names. The scopes are `roots` (a basename
  counts across the type's whole code-root set), `package` (it
  counts within one directory only), and `off` (no dupe check
  for the type); a type declares its scope with `dupes:` —
  `false` also spells `off` — and may name basenames the rule
  allows anyway with `dupe_allow:`. Undeclared, the scope
  follows the type's extensions: gdscript is `roots` (a
  `class_name` registers project-wide, so two same-named scripts
  anywhere are one hazard), python is `package` (modules resolve
  by dotted path — `attr.converters` and `attrs.converters` are
  different modules — so a basename only collides inside one
  directory, which is also why an `__init__.py`, one per package
  directory by construction, is never a dupe; no special case
  exists for it), and any other type is `roots`, the scope the
  check shipped with. A Godot tree's verdicts are therefore
  unchanged unless its declaration opts into another scope, and
  a Python tree's generated CI (the `setup ci` file-cap job just
  runs this check) is green out of the box. `--type NAME` runs
  one configured type; `--limit N` overrides that type's cap for
  the run (and is refused without `--type` — with independent
  limits a bare override has nothing to apply to). A malformed
  declaration is refused in plain words before anything is
  checked, and a run over no files at all is an INFO, never a
  vacuous PASS. This is the generic answer to the Godot
  toolset's `script-cap`, which stays Godot-shaped by design:
  file-cap has no stray-file rule — its universe is the tree's
  `code_roots`, full stop.
