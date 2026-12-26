## The standing state, journal form (the prior generation)

This page is the journal composition's state life: how the
journal form served the board its standing state. It stands
as the prior generation's record, in the journal form's own
terms. The board is served now by the domain serve
([domain-serve.md](domain-serve.md)): `/state` answers the
read layer's prepared document, no journal stands in that
composition, and the bounded answers this page describes —
the maintained slice, the patch, the point read — are the
domain read layer's to state in its own pages. The legacy
framing below covers the whole page, not only the whole-feed
life at its end.

The board is served its **standing state**, not the whole
journal (#1260, from the Author's question of 2026-12-18:
"Why do you need all of the events?" — and her diagnosis:
the monitor widgets were set for forever instead of the
past ten minutes or so, until expanded). Everything the
page renders is current state — the latest standing record
per subject — or a bounded aggregate: the movement
figures' hour and day, the monitors' series. So the fold
runs on the journal's host (`gameright.signal.statefold`:
the page's own fold, ported — the same lifecycle matching,
GPU aliasing, desk naming and open set), and `GET /state`
serves its output as one compact record: the standing
items, the open set of workers with their standing
records, the desks, the GPU tenant and staged jobs, the
triggers' latest records, the figures' counts, and the
monitors' default series. The page's first answer is
that record's bounded slice (`?initial=1`, #1354): the
desks, the open set of workers whole, the items they
hold and the desk-level items still standing open, the
GPU channel, the triggers' latest failed firing per
trigger, and the small aggregates — derived from the whole
record by one derivation, so the paint and the record
it previews cannot disagree about the present. On the
Postgres backend the slice is maintained in the
journal and refreshed on the append cadence; the
initial read is the maintained row alone, inside the
Author's half-second at any journal scale, because its
cost is the present's size. The whole record follows
behind the paint as the next answer — sized by the
subjects standing in the window, not by the window's
events — and the scene stands complete from it; no
backfill stands behind the paint.
The monitors' default window is the **last 10 minutes**:
41 computed points at 15-second spacing. Expansion
reaches the standing 24-hour window on demand as 97
computed points at 15-minute spacing (`?series=long`),
and the scrub's exact read is a point query (`?at=T`):
points and counts, never events. Staying current costs a
**patch** (`?from_seq=N`, with the standing long-poll
wait): the subjects whose standing record changed since
the reader's cursor, the removals, the fresh aggregates,
and the transient movements themselves — the only events
the state life ever carries, riding in for the travellers
and the settle render. The patch's triggers leg is
bounded the same way (#1497): it carries the evidence's
latest tracked firing per trigger and repo — the only firing the
page's fold ever reads — with the webhook and reported
reads whole, never the window's firing history, which
stands in the full record alone; a patch that re-shipped
the history on every firing shipped the fold, not the
delta, whatever its label said. A cursor the host cannot honor —
ahead of the head, or older than the window's first
standing sequence — is answered with a fresh full record
under `reset`, never a wrong patch. On the standing
path the patch's other side is the bounded record the
serve itself stood at the reader's cursor, kept beside
the answers it serves (GR #1696): the diff of the two
bounded records is the patch — the subjects the window
changed, the removals for the rows it closed — and a
cursor whose bounded record the serve no longer keeps
is answered under `reset` the same way, the standing
rows holding no past to re-derive it from. The monitors'
headline figures are the record's own counts (GR #1478):
the fold's desks and workers figures ride every answer
whole — the first, the full record behind the paint,
and every patch — and the page reads them, never
re-counting them from its subjects. The page's subjects
are a reconstruction of the state (a bounded slice,
then a patch accumulation); a figure re-counted from
the reconstruction reads the reconstruction, and its
gaps once headlined 2 over a state counting 13 while
the state's count stood in the same record, unread.
The one figure no served count carries is a view
scope's (GR #1323): a scoped viewing's figure is the
scope's own, counted over the scoped drawing it
headlines. The Users series
reads the endpoint's own read samples: every public read
notes its viewer count with its moment, and a series
point carries the last sample at or before it; the long
answer names the first retained sample's moment
(`users_from`), so a span the samples do not reach reads
as what it is. A parity fixture stands in the suites
holding the host fold and the page's event fold to the
same output on the same corpus, view by view, so a
divergence between them fails loudly instead of
drifting.

On the Postgres backend — the deployment's — the state
is computed **at the journal, as an SQL view** (the
Author, 2026-12-18: "You should have an SQL view that
gets everything it needs as the first call."). The
`signal_state` view and its functions
(`gameright.signal.stateview`, versioned with the package
and applied when a Postgres journal opens) returned the
standing state whole in one statement — the record and
the head it stands at together — and the endpoint served
the view's rows as its first call, so on refresh the
page stood complete from that call and nothing arrived
in phases behind it. **That form stands retired**
(GR #1656, completed by GR #1682): the page reads
standing rows — the endpoint composes from the journal's
standing rows and the `standing_samples` table — and the
view and its composition functions stand removed from
the schema a Postgres open applies. The patch's other
side is the same journal's subjects function at the
reader's cursor; the expansion and the scrub were its
series and point functions, whose reads are now the
standing series and counts over `standing_samples`; the
viewer samples stand in the journal's own
table, noted by the endpoint on each read. The fold
remains the parity fixture's judge and the serving form
on the local backends (SQLite / JSONL), where no SQL
view stands: a second fixture holds the view's record
and the fold's record to the same output on the same
corpus, field by field. Worker identity in the record is
**canonical** (#1282) — the view's join, carried now by
the standing derivation: a seat's records join on the
shortest prefix-related id standing in the window — the
short form its desk's emissions carry and the full UUID
the reader observes are one worker — so a finished
landing on either form dissolves the seat.

The legacy whole-feed life remains as the
page's read of an endpoint that does not yet serve the
state form, in Batch A's staged/delta form (#1223); the
state life takes effect on the live page when the
deployment next upgrades onto a release carrying it.

The Postgres store supervises its own connection (#1535).
The journal's main connection is a process-lifetime object,
and a server-side loss — the database restarted, the
backend terminated — is a recoverable state the store
treats as one: an operation that meets the lost connection
hands it to a recovery standing inside a stated bound
(120 seconds), which retries the re-establishment on a
bounded backoff until a fresh connection answers a probe,
and the operation retries on it. While a recovery stands
in flight the health answer names the state — `store:
recovering`, with the bound and the outage's elapsed span,
the count stated as the last the store answered — instead
of a bare refusal. The bound exhausted, the store latches
the connection lost and refuses every operation with the
reason named, and the serve ends on the same word: its
own watch reads the store's state and stops the server,
so the deployment's restart-on-failure supervision fires
— where before the cure a serve whose connection died
stood live and silent indefinitely, answering a refusal
no supervisor could see as a failure. No second
supervisor stands in the cure; the serve reads its own
store, beside the pumps that already do.
