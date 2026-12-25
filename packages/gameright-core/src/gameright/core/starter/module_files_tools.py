from __future__ import annotations
from .plan import _Plan
from .indexes import _protocol_doc
from .constants import _title


def _module_files_tools(plan: _Plan) -> dict[str, str]:
    files: dict[str, str] = {}
    if plan.has("refactor"):
        files["protocol/refactor.md"] = _protocol_doc(
            "Refactor",
            "splitting or moving code or docs — any change whose shape is the point",
            """The split-and-move recipe. A refactor changes
shape, never behaviour; a change that needs both does the
refactor first, proves it, then changes behaviour on
top. Feature work on the same system is not a refactor,
and this recipe does not bind it.

## No new code

A refactor only rearranges what already exists.

- No features, tunables, comments, renames, reformats or
  drive-by cleanups; no better API; no generalizing two
  vaguely similar features.
- No helper that was not already in the tree, except a
  shared-module extract of near-identical existing bodies
  (same control flow; renamed locals are fine).
- Minimum edits to relocate lines and keep the tree
  working. Wiring is not new behaviour: a type annotation
  on a moved line, a load or import of the moved code, a
  one-line facade delegate, an explicit host or context
  parameter on a moved function. (Godot: `: Type`,
  `load()` / `preload()`, `host` / `pt` / `ui` / `p` on a
  moved `static func`.)

## Placement

Split a file into a facade and a folder of helpers:

- The facade stays beside its folder, in the area the
  file already lives in; the helpers live in a folder
  named by the facade's stem, with the repeated stem
  trimmed from their names. Facade-less families that
  share a first token (two or more files) get a folder
  named by the token and no facade.
- Depth stops at the stem folder; folders stay inside
  the existing area. A cluster over nine files splits
  one level into sibling stem folders. Loose single
  files stay loose. Facade names and public names never
  change.
- Naming: drop the leading `<stem>_` from a helper's
  name. Keep a qualifier — the last stem token, then
  more, up to the full old name — when the trimmed name
  is generic (`util`, `parts`, `act`, `view`, `core`,
  `hub`, ...), two characters or fewer, or equals
  another file's basename anywhere in the repo.
  Basenames are unique repo-wide; no second `util` file.
- A new helper from a split goes into the facade's
  folder. A move or rename carries every sidecar and
  every path that names the file with it.

## The split

1. Name the split: what moves, from where, to where, and
   what stays. Write it in the task or the change itself
   before touching anything.
2. Split the largest file first, one cluster per batch,
   then stop. Move in the smallest steps that each leave
   the tree working; run the affected checks after each
   step, not at the end.
3. Helpers are moved code, not new logic: they take the
   state they read as an explicit parameter (the host,
   the context) instead of reaching back. No circular
   references: the facade loads its helpers; helpers
   never load the facade. (Godot: the facade `preload()`s
   its helpers; a helper that needs facade-held state
   takes it as a parameter or loads it by path, never by
   preloading the facade.)
4. Update every surface that names the moved thing in
   the same change: the code map, the routes, the
   indexes, the docs that cite it. One code-map row plus
   the cluster is enough context to work from; leave
   topic docs alone unless behaviour changed.
5. Never split a file under a pinned archive or a frozen
   record.

## Proof

- A line-multiset compare against the original: the
  moved lines, qualifiers stripped, are the same
  multiset before and after — nothing added, nothing
  dropped, nothing reworded.
- The tree's checks and smokes for the touched areas,
  run before the split and after it, with the same
  result.

## After a move or rename

The tools cannot see these; check them by hand, in one
batch, gates once:

- Prose globs and patterns that name the old file
  (`dir/stem*`, `stem_*`).
- The old basename, repo-wide, in docs, config and code
  — records (changelog, history) keep it; live surfaces
  never do.
- String-built paths, and any test, shot or tool code
  that names the file.

## Checklist

- [ ] The split is named before it starts.
- [ ] No new code: only the wiring a move needs.
- [ ] Placement and naming follow the rules above.
- [ ] Line-multiset compare is clean; checks and smokes
      match before and after.
- [ ] Code map, routes and indexes updated in-change.
- [ ] The old name survives only in records (changelog,
      history), never in live surfaces.""",
        )
    if plan.has("tools-code-map"):
        files["design/tools-code-map.md"] = """# Tools code map

Status: index
Read when: finding which files one of the project's own tools owns

The second code map: the project's own tooling is a separate
universe from the product code — its own systems, its own
rows, its own churn — so it gets its own map rather than
crowding `design/code-map.md`. The format and the discipline
are the same: one row per system, live files as backtick-
ticked paths, patched in the same change as the code.

| System | Live files |
| --- | --- |
"""
    for area in plan.tool_areas:
        files[f"protocol/tools-{area}.md"] = _protocol_doc(
            f"Tools: {area}",
            f"a {_title(area)} job needs a tool, or one is being added",
            f"""The {_title(area)} tool catalogue: the fine
detail under the `protocol/tools.md` facade. One row per
job; the detail column names the tool's own doc or help.

| Job | Tool | Detail |
|---|---|---|
| <a {_title(area)} job> | <the tool> | <where its contract lives> |

Catalogue rules: a tool appears here when it exists, with
its owner; a job with no tool says so in its row rather
than leaving the next session to guess.""",
        )
    return files
