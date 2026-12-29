## The everyday loop

Read before you write:

```bash
gameright doc roadmap list          # the standing summary: counts per state, one line per group, the pen and stretch as counts
gameright doc roadmap list --all    # the whole plan, groups and every open item
gameright doc roadmap show --id first-piece   # one item or group, in full
gameright doc roadmap show          # the roadmap itself: mode, counts, pace
gameright doc roadmap check         # source valid? renders current?
```

Record work as it happens. For an item that cites issues,
the recording act is on GitHub — **close the issue**; the
item's state follows at the next generation, and there is no
status to remember to flip. Through `set` you maintain
everything else — the citation itself, the fallback status,
manual items' state — never by editing a render:

```bash
gameright doc roadmap set --id first-piece --issue 123     # tie to a GitHub issue
gameright doc roadmap set --id first-piece --issue 123,124 # or to several
gameright doc roadmap set --id new-idea --milestone M2     # out of the pen
gameright doc roadmap set --id hand-kept --manual "no board for this; reviewed weekly"
gameright doc roadmap set --id hand-kept --status done     # a manual item's state is its stored status
gameright doc roadmap render        # refresh every surface (derives live when it can)
gameright doc roadmap check         # prove nothing drifted
```

Useful `set` facts: an empty `--issue ""`, `--manual ""`,
`--ahead ""`, `--needs ""`, `--subgroup ""`, or `--want ""`
clears that field; an empty group flag (`--milestone ""`)
moves the item back to the holding pen; `--stretch false`
clears a stretch mark. Edits are surgical — comments and unrelated lines in
the source survive. Run `check` in CI: it fails on the
source's own defects — a malformed item, a broken citation,
a join that does not close — and on surfaces the landing
regeneration itself would refuse (the README markers gone
while the surfaces stand). A render that is merely *behind*
the source is not a failure: the surfaces are derived
content, and derived content pays no adjudication. The
check names each behind surface as a **regeneration note**
and passes; the auto-render workflow regenerates the
surfaces at landing and verifies the regeneration is
idempotent on the landed tree. You never owe a hand-render
inside a change to keep CI green — run `render` in a change
only when you want the refreshed surfaces reviewed as part
of it.

One subtlety the notes name for you: a note is stated
on the sitting judge's own basis. CI's `check` cannot read
the board (no signed-in `gh` there), so it judges the
surfaces against the source's **stored** statuses; a local
check with the board readable judges them against the
**derived** state. A surface can therefore read current
under one judge and behind under the other, and each note
says which basis it was read on and why the surface is
behind — the board moved since the render (the surfaces
still agree with the source as stored; the lag is the
stored statuses', and `render --sync-stored` is the bridge),
or your own source edits left it behind. A note is a report,
not a verdict: freshness never decides a check's outcome.

When you want the full reading — both judges at once —
`diagnose` performs it:

```bash
gameright doc roadmap diagnose        # both judges, causes named
gameright doc roadmap diagnose --fix  # apply the remedies it performs
```

It runs the check under both judges, names each surface's
freshness on each judge's basis with its cause, and lists
any stored-vs-derived divergence item by item with both
states. The divergence is the one failure diagnose still
names: a stored status the board has moved past is authored
source data the landing regeneration renders *from*, so no
regeneration settles it — `render --sync-stored` does, and
`--fix` applies it (and the plain render, when a surface is
behind on the stored basis) and re-runs both judges over
the fixed tree, so the report closes on the pair of
verdicts a fix must satisfy together. When the board cannot
be read, the diagnosis names no cause — the two cannot be
told apart offline — and reports the state UNMEASURED,
exactly as `check` degrades.

Two more item fields worth knowing: `needs:` records what an
item waits on (the CPU/GPU split is the motivating case), and
`group:` names a finer subgroup. In the what-remains lists,
a group's open work renders grouped by subgroup **only when**
its items actually split across more than one key — otherwise
it renders flat.
