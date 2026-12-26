## `gameright doc prune`: automatic log pruning

The demo's `session module clean`, reborn the way the audit's redesign
asked for it: instead of a weekly `--new-week` wipe ritual, pruning is
by **total size**. The command measures a tree's whole `_logs/`, and
when it exceeds the budget (default 100 MB, `--max-mb N` to change)
it deletes the **oldest runs first** — a run is a stamped summary
plus its same-stamp companions — until the tree fits.

```
gameright doc prune --root ~/path/to/game-repo
gameright doc prune --root ~/path/to/game-repo --max-mb 50 --apply
```

Safety is the design centre, because this command deletes:

- **Dry-run by default.** Without `--apply` it only reports what it
  would delete (each file with its size and age). Deletion never
  happens on a plain run.
- **Nothing outside `<root>/_logs/` is ever touched.** A symlinked
  `_logs/` is refused in plain words, symlinked files are never
  candidates, and every file is re-checked against its job folder
  before it is unlinked.
- **Each job's newest run is always kept**, so `gameright look summary`
  always has something to read; legacy `summary.txt` files are kept
  too. `index.txt` is never deleted — after a prune it is rewritten
  keeping only the rows whose summary file still exists.
- A tree with no `_logs/`, or one already under budget, degrades to a
  plain-words INFO result with exit 0, like the rest of the group.

It lives in the doc group — the repo's writing group, home of the
doc-patch library — because it deletes; the look group stays purely
read-only (Vira's ruling, 2026-12-07). It still pairs with
`gameright look summary`: prune keeps each job's newest run, and summary
is how you read what remains. The write is explicit in its help
and the `--apply` flag. Validated on a copy of the
demo's real logs (prove, build-gate, gd-load-check, dupes;
1,553,945 bytes): a 1 MB budget freed 546,606 bytes across 17 old
runs, every job's newest run survived, and `gameright look summary` read
the pruned jobs back correctly.
