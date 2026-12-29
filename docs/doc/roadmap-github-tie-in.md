## The roadmap's GitHub tie-in

**The GitHub tie-in.** A roadmap item and a GitHub issue can
name each other, from both sides. From the roadmap side, an
item's `issue:` field records the number of the issue it
tracks — or a comma-separated list of numbers (one item per
issue number; `add --issue` and `set --issue` write it, an
empty `set --issue ""` clears it). That citation is what makes
the item's state derivable: the board is the source of truth
and the roadmap a view of it, so generation computes the state
from the cited issues rather than trusting the stored status.
An item with no board to cite carries `manual:` with the
reason its state is kept by hand instead. From the GitHub
side, one label per group — **`milestone:<id>`** in milestone
mode, e.g. `milestone:M3`; **`pillar:<id>`** in pillar mode —
is applied to the group's issues. Creating those labels is a
human act: the tool never writes to GitHub. Reports show the
tie where a reader is working through items — the
what-remains entries in `ROADMAP.md` and `list` output carry
the linked issue as `#123` (a list as `#123, #124`) — while
the README block and the badge stay at summary granularity.

`gameright doc roadmap issues` reconciles the two sides. It is
a **read-only drift read**: through the `gh` CLI (the repo is
`--repo owner/name`, or inferred from the tree's git origin)
it reads the issues carrying group labels and the issues items
name, and reports every disagreement. The default report is
the summary — the drift counted per kind and per group, the
taxonomy and milestone-field kinds counted but not split by
group; `--milestone <id>` (or `--pillar <id>`) serves one
group's disagreements with that group's own verdict, and
`--all` serves every disagreement in plain words — an
issue carrying a group label no roadmap item claims, an item
naming an issue that does not carry its group's label, and the
two board-vs-fallback state disagreements: a closed issue
means its item derives done whatever the stored fallback says,
and an item stored done whose cited issue is still open
derives not-done. No drift is a PASS; nothing readable to
reconcile (no labels, no `issue:` fields) is an INFO, never a
vacuous PASS; and a missing `gh`, a failed read, or an
uninferable repo degrades to a plain-words INFO rather than a
crash.

`gameright doc roadmap sync` is the deliberate bridge back:
the one roadmap action that writes based on GitHub state on
its own initiative. It
reads the same universe as the drift read (same `gh`
discipline, same INFO degradations — a degraded sync writes
nothing) and writes only the local source, through the same
in-place edit machinery as `add`/`set`:

- **Status pull** — a linked issue that has closed moves its
  item's stored status to `done`, and each change is reported
  (for an item citing several issues, only when **all** of them
  have closed — the derivation rule). This keeps the offline
  fallback fresh; generation derives live either way. The
  reverse never happens silently: an open issue under a done
  item is reported as a conflict for a human, not flipped back.
- **Holding-pen import** — a labelled issue no item claims
  becomes a new holding-pen item (title from the issue,
  `issue:` set, status from the issue's state — a closed
  issue imports as done). Its group label is recorded in the
  report as the *suggested* assignment; sync never assigns a
  group itself — assignment stays a `set` decision.

`--dry-run` prints exactly what would change and writes
nothing; the write run prints what it changed. Sync is
idempotent: unchanged GitHub state means no changes, and it
says so. The automated loop is **tag → render**: label new
work and close finished work on GitHub, then `render` — the
state derives from the board as the surfaces refresh. `sync`
remains for the two jobs derivation does not do: importing
labelled issues into the holding pen, and pulling stored
statuses forward so offline reads start from a fresh fallback.

**The render names the divergence it creates.** The two
judges of a rendered tree read different states: a live
`check` derives from the board, while a judge that cannot
read the board — CI, where `gh` is not signed in — compares
the surfaces against the source's **stored** statuses. A
render that publishes a derived state over a disagreeing
stored status therefore used to pass locally and fail in CI
as "stale", with the cause nowhere on the render's own
output. The render lists every such item with both
states — stored and derived — and names the consequence and
the remedy, at the moment the divergence is created.
`render --sync-stored` is the remedy in the same command:
the derived statuses are written into
`design/roadmap.yaml` through the same in-place edit
machinery as `set`/`sync`, each change named on the output,
so the source both judges read stores the states the
surfaces carry. Since the regeneration-at-landing rework
(#733) the check itself no longer fails a surface for being
behind on either basis — freshness is a regeneration note,
stated on the sitting judge's own basis — and the
divergence is the one disagreement that still fails, under
`diagnose`: it is authored source data, and no regeneration
settles it. Without the flag, a render never writes a stored
status — the naming is the whole intervention, and the
divergence stays a decision for the operator. A
`--sync-stored` render whose board cannot be read brings
nothing along and says so; the source stands as stored.
