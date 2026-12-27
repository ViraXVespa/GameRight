# The look group

Status: current plan
Read when: the look group's design — the read-only lookup surface, both halves
Code: `packages/gameright-look/`, `packages/gameright-godot/src/gameright/godot/look/` (code-map: `gameright-look`, `look context`, `look find`, `godot look`)

The look group is the read-only lookup surface: find things in a tree without dumping files into the session. It is the demo's `find.py` rebuilt as registry commands, and it divides like the prove group does — a generic half (`gameright-look`, engine-free, working on any tree) and a Godot third in the Godot toolset (`look scenes`, `look facade`, `look scripts`: .tscn nodes and attached scripts, headers only; a facade script and its cluster helpers; the GDScript function inventory).

## Core invariants

- **Read-only, and it degrades in words.** Every missing or unknown target — a name with no declaration, a door with no card, a root that does not exist — returns a plain-words INFO result with exit 0, never a stack trace or a hard failure. A lookup that finds nothing has still answered.
- **Bounded output is the product.** The group's purpose is the session's context budget: every command's answer is capped by design (per-section caps and a ~12 KB packet cap in `look context`, a hard 8 KB brief in `look summary`, hit indexes instead of hit dumps in `xref`). What does not fit is staged, not spilled — the full context packet is written to its `_logs/look-context/` detail file and the truncation note names it.
- **The tree declares where its code lives.** A tree that declares `code_roots` in `design/routes.yaml` is searched under those roots, leading in declaration order, plus `design/` and `data/` — the declaration says where the code lives, not where the docs or data live. A tree that declares nothing gets the Godot layout's folders, exactly as before. A declaration that cannot be read is reported in plain words with nothing searched, never silently defaulted past; an explicit `--path` names the whole search universe on any tree.
- **Roots resolve by project markers.** `--root` defaults to the project tree the working directory is in — the nearest ancestor carrying a project marker (a `.git` entry, a `design/` folder, a `project.godot` file, or a `CHANGELOG.md` beside a `changelog/` folder) — and refuses in plain words when no tree stands over the working directory. Point the group at a game repo and it assembles its answers from that repo's routes, codemap, and design docs.

## The parts

- **The find batch** — `xref` (text search: a few hits print directly, many hits print a per-file index, `--expand FILE` lists one file's hits), `func` (one GDScript or Python declaration and nothing around it; multiple declarations are listed for a pick), `route` (one door or job card from `design/routes.yaml`), `stat` (bytes, lines, BOM, EOL, indent counts), `changed` (git-changed paths with sizes, with scope/since/history forms). The demo's `--prior-week` mode is not carried over: the week system stays with the game repos.
- **The context packet** — `look context`: a bounded packet for an area, system, or keyword, assembled in one call. [look-context.md](look-context.md).
- **The run brief** — `look summary`: a job's last run in brief, extracted from the demo-layout run logs (`_logs/<job>/index.txt` plus one stamped summary per run) under the 8 KB cap however large the raw log is; the full log stays on disk and is only ever read in slices. Of the demo's session module, only the brief read is carried: `dump`/`share` are superseded archaeology, `py`/`scratch-server` are dropped, and `clean` returns as `gameright doc prune` in the doc group.
- **Stored output, paged** — `look output` reads the output store's handles: a command body that exceeded the contract budget is stored whole under `_logs/output-store`, and the caller is served its head, its verdict lines, and its tail, with the handle named in the omission note. The store is a cache, explicitly — pruned by count and total size, deletable whole at any time, never the source of a fact; a handle whose entry is gone degrades to a plain-words INFO and the remedy is re-running the command. (The store itself is core's contract machinery; this command is its reader.)

## Jobs

| Job | Open |
|---|---|
| The context packet | [look-context.md](look-context.md) |
