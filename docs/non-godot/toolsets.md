## What you get

- **core** — the CLI itself, the federated registry, the
  generated CLI/MCP/catalog surfaces, the MCP server that
  serves them (`gameright doc mcp`, read-only unless
  `--write`), the changelog machinery
  (`gameright doc changelog`), and the deps gate
  (`gameright prove deps`, which judges the toolsets actually
  installed — on this path its universe is the generic toolsets'
  own deps, and Godot is never in it).
- **look** — context packets and the find batch: assemble a
  bounded packet from a tree's declared sources instead of
  dumping files into a session, find definitions and
  references, read run-log summaries back in brief.
- **prove** — the engine-free static checks: the registry
  contracts check, catalog-vs-docs checks, the routes/design
  load-graph, the doc-size sweep, a tree's own selftests, and
  the diff-driven umbrella that selects checks from a change
  set. ([prove.md](../prove.md))
- **doc** — the design-documentation system: bounded doc
  edits (`doc patch`), the task-file lifecycle (`doc task`),
  the tunables numbers layer (`doc tunable`), the code-map
  table (`doc code-map`), and log pruning (`doc prune`).
  [doc.md](../doc.md) presents the group as the system it is.
- **media** — ffmpeg clip edits with the compose layer, and
  placeholder SFX generation. ([media.md](../media.md))
- **img** — the image commands (info, compare, key, matte,
  remap) over the imglib library. ([img.md](../img.md))

## What you don't get

The Godot toolsets are the screenshot-and-gates half of the
harness, and they are genuinely Godot-shaped: `shot capture`
and `shot flow` drive a Godot project through the shot
protocol the game itself implements; the runtime gates load
and run a Godot project; the godot-qa checkers read GDScript.
On another engine, GameRight's evidence story is the generic
half — static checks, diffs, image comparison, logs — and
screenshot evidence from your own engine's tooling plugs into
the same `_logs/` discipline rather than coming from
GameRight. The ship group (Godot release exports — the web/Pages
target and the itch.io target — and its stamping) also
stays behind: it ships in the `gameright-godot` distribution
and exports Godot builds.
