## The automated loop: tag → render

The loop above is the by-hand one. Once a roadmap is tied to
GitHub (items carrying `issue:`, group labels —
`milestone:<id>` or `pillar:<id>` — applied to the repo's
issues), GitHub drives the state itself:

```bash
# on GitHub: label new work with its group label; close issues as work lands
gameright doc roadmap render        # state derives live from the board
gameright doc roadmap check         # prove the surfaces carry the derived state
```

`list`, `show`, `render` and `check` read the board through
the `gh` CLI (the repo is `--repo owner/name`, or inferred
from the tree's git origin) and compute each cited item's
state on the spot; every output names the derivation — which
items' derived states differ from the stored fallback, or
that the board agrees. When the board cannot be read whole
(no `gh`, no inferable repo, no network, a cited issue that
does not answer), derivation degrades honestly: the surfaces
fall back to the stored statuses and the output **says so** —
"state NOT derived … source-state, UNMEASURED against the
board" — and `check` returns INFO for the derivation pass
instead of failing an offline run or silently passing it.
The stored statuses are the fallback, so keep them roughly
fresh: that is the one job `sync` still does on the status
side.

`sync` reads the same universe, through the same `gh`
discipline, and writes only the source:

- a linked issue that has **closed** pulls its item's stored
  status to `done` (for a multi-issue item, only when **all**
  its cited issues have closed) — the fallback stays fresh
  for offline reads;
- a labelled issue **no item claims** is imported into the
  holding pen (title and `issue:` from the issue, status
  from its state), with its group label reported as the
  suggested assignment. Sync never assigns a group itself —
  the pen is the honest place for unassigned work, and
  assigning it is still your `set` call;
- an **open issue under a done item** is reported as a
  conflict for a human. Sync never flips a done item back.

Run `sync --dry-run` first whenever you want to see the pull
before it lands — it prints exactly what would change and
writes nothing. Sync is idempotent (a second run over
unchanged GitHub state changes nothing and says so), and a
degraded sync — no `gh`, no network, no inferable repo —
reports a plain-words INFO and writes nothing. The drift
read (`issues`) stays the read-only way to see disagreements
— labels, citations, and board-vs-fallback state — without
acting on them.
