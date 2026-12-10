# gameright-doc

The doc toolset of [GameRight](../../README.md): the document-writing
commands, extracted from the original `wdbtools` package (GameRight
reorganization, step 4). It stands on
[gameright-core](../gameright-core) and registers its commands through
core's federated `gameright.commands` entry point, exactly as a
third-party toolset would; installing only gameright-core yields a
working CLI without this group.

- `gameright.doc.patch` — `gameright doc patch`: bounded, idempotent
  doc edits (replace, ensure-line, set-read-when, write, replace-file,
  apply), with the refusal-before-write safety invariants.
- `gameright.doc.tasks` — `gameright doc task`: the shared task files
  in `design/tasks/` (list, show, new, update, done, index, check).
- `gameright.doc.tunables` — `gameright doc tunable`: the numbers
  layer in `design/tunables*.md` (get, set, add, list, diff).
- `gameright.doc.codemap` — `gameright doc code-map`: the
  `design/code-map.md` table (check, row, patch, sweep).
- `gameright.doc.roadmap` — `gameright doc roadmap`: the
  `design/roadmap.yaml` single source of truth for a project's
  roadmap (init, pillar, milestone, add, set, list, show, render,
  check, issues, sync),
  with milestone state derived from item progress (planned /
  audited / in-progress / done) and the README progress block,
  `ROADMAP.md`, and shields badge generated from the source.
  Pillars group milestones, and milestone-less items sit in a
  holding pen until they are assigned. Items can name the GitHub
  issue they track, and the read-only `issues` action reconciles
  those fields with the repo's `milestone:<id>` labels. `sync`
  is the writing counterpart: the one roadmap action that writes
  based on GitHub state — it only ever reads GitHub and writes
  the local source — pulling a cited item's stored status
  forward when its issues close (a multi-issue item pulls to
  done only when *all* its cited issues are closed) and
  importing labelled issues no item claims into the holding
  pen; `--dry-run` shows what would change and writes nothing.
- `gameright.doc.prune` — `gameright doc prune`: prune old run logs
  under `_logs/` to a total-size budget (its run-log index machinery
  is core's `gameright.core.session`).
- `gameright.doc.docio` — the shared support module: BOM/EOL-preserving
  text I/O every writer above stands on (the Godot lint writers in
  the root distribution import it from here too).

The group's heaviest command, `gameright doc changelog`, is *not*
here: the changelog mechanics are gameright-core's, by the standing
ruling that what everything requires lives in core.
