# The journal is the record

Status: record
Read when: signal — The journal is the record

Every movement lands in an **append-only, hash-chained journal**
(SQLite, the store settled by prototype measurement) as an event
in a fixed envelope: type, the time it happened and the time it
was observed, its provenance (`reported`, `observed`, `derived`),
the source record's identity and hash, and a summary. There is
**no current-state database**: any signal that needs current
state resolves it live from the source at handling time, and if
the journal and the source ever disagree, the source wins and
the journal gets a correction event. History is never edited.

An event may also carry a **viewer line** (the `line` field):
at most 15 words of plain language for an outside viewer,
written by the worker doing the work at the moment of movement —
on a worker lifecycle, a field of the `worker.started` /
`worker.finished` emission itself (the dispatch/finish wrapper,
`gameright signal emit started --line "..."`), never a separate
act and never written by anyone else on the worker's behalf. The envelope
holds the words verbatim and refuses a line over the limit
rather than trimming it. Where no line was authored, the served
item may carry one **extracted** from the source text the event
states — a heading or bold lead the source wrote, or the
human-written title its opening movement carries, in each case
its first sentence cut at a clause boundary — and the served
item names the line's provenance (`line_source`: `authored` or
`extracted`) beside it, so a fallback line is never dressed up
as an authored one. The adapters' manufactured labels (a
comment-by line, a claim record, a CI rollup) state no
source text and yield no line: extraction preserves the
source's own words, and a label was never written for a viewer.
No model stands anywhere in that path; a source that cannot
yield a clean line inside the limit yields none.

An event may likewise carry a worker's **work label** (the
`label` field): the worker's own words for the work in its
hands, riding its `worker.started` emission (the script
reader derives it from the worker's own task brief). The
board states a worker's name from the label where one
stands — the raw session identifier in the `worker` field is
for joins in the feed, never for a viewer's eye.

An event may likewise carry a worker's **GUIP phase** (the
`phase` field, #1079): the step of the work loop the worker
stands in — `gather`, `understand`, `implement`, or `prove`
— stated by the worker itself on its lifecycle emissions
(`gameright signal emit started --phase ...`): its started
states the step it takes the work up in, its finished the
step the work ended in. The field is optional and additive —
an emission without one is complete as it stands, a phase
outside the four steps is refused in plain words at every
door, and nothing infers a phase from silence: the phase is
the worker's own signal, or it is not in the journal at all.

The board reads a standing worker's phase in two kinds,
named apart wherever the read stands (its flyout names
which): a **stated** phase is the worker's own, from its
standing lifecycle; a **derived** phase is the board's
coarse read of a worker that stated none, computed from
what the journal can see — a PR standing in review for the
work reads `prove`; the worker's own movements past the
start of its open lifecycle read `implement`; a worker
that has only started reads `gather`. The implement read's
evidence is the worker's own record — its activity and
screen movements, wherever they stand in the fold — and
not the current item's event list: a worker's movements
carry tool and screen references, never its item's
reference, so an item-scoped read sees none of them and
stood every silent worker at `gather` whatever its work
(the Author's finding, #1178, cured in that form). The derivation never names
`understand`: that step is the worker's alone to state,
and a board that derived it would be claiming a step it
cannot see. On the board a worker's distance from its desk
reads its phase — Gather nearest the desk, then Understand,
then Implement, Prove farthest, banded down the desk's own
column — and the working motion breathes in a per-phase
character (the breathe quickens and deepens as the loop
advances: Gather slowest and shallowest, Prove quickest
and deepest), thinning to the one standing motion under a
deep fit, in the fit's own order.
