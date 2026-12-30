# Corpus population at initialization (GR #1772)

Status: current plan
Read when: signal — Corpus population at initialization (GR #1772)

The domain tables stand populated at a signal server's
initialization by the one act the GitHub boundary law
reserves for bulk questions: the corpus pull
(`domaininit/`). One pass over two paginated
endpoints — the repository's issues in all states, pull
requests among them, and its issue comments whole — and
the repository's design documents beside them (GR
#1883: `design/roadmap.yaml`, `design/routes.yaml`,
`design/code-map.md`, one contents request each): the
status packet's db read draws the roadmap and the door
counts from those rows, and a population landing none
would stand the new server's read unable to answer. No
per-question queries stand anywhere on the path, and no
schedule repeats the pull. After initialization,
currency is the signals' alone.

The landing is the write side's own forms, not a path
of the pull's: each corpus record lands as the delivery
the ingress would have received for it, judged by
`domainwrite`'s writer — a plain issue as an `issues`
delivery, a pull request as a `pull_request` delivery,
every comment in the order it was made as an
`issue_comment` delivery against its issue's corpus
record. The population therefore stands exactly as the
signals would have stood it, and the relations the
payloads carry — the claim movements the comments
carry — land under the one derivation that judges both
layers, in their own order. A comment whose issue
stands outside the pulled corpus lands nothing and is
counted, never guessed at.

The manifest states the measured cost. The specimen
pull the house ran by hand recorded a rate-counter
delta of ~10 calls against ~53 pages fetched, and that
figure stood unverified: a shared pool's counter moves
for every consumer drawing on it, and its delta is not
any one pull's cost. The shipped manifest counts what
the pull itself does — every request issued, by
endpoint and page, recorded as it is made — and states
that count as the cost; the counter's before-and-after
readings (two measurement calls, named as the
measurement's own) stand beside it as the observation
they are, and the specimen's figure is named in the
manifest as superseded by the measurement. One change
from the specimen makes the count possible: the
specimen pulled with `gh api --paginate`, whose output
merges the pages into a single array per endpoint, so
no page count stands in its own output (its ~53 pages
were arithmetic from the totals); the shipped fetcher
requests each page explicitly, so every request is a
counted fact of the act itself.

The documents land through the documents writer
(`domainwrite.upsert_repo_document`) on their
(repository, path) key, and the manifest counts them
landed beside the corpus's counts, with the documents
the platform positively stated absent named as absent
— a repository carrying no such document lands no row,
which is the read's omission form. Their currency
after initialization is a signal's: a push delivery to
the repository's default branch that moves a design
document is the standing trigger. The delivery names
the paths it moved and carries no file body, so the
serve reads exactly those documents through the same
standing access, in the delivery's own handling, and
the writer lands their new forms in the delivery's
transaction; a removed document's row is removed with
it, and a read that cannot answer refuses the
delivery's write whole rather than land a sha without
its body. A push to any other ref moves nothing. The
watched repos' webhooks carry the `push` event for
this; the widening is a deployment act the setup text
names.

The catch-up takes a watermark form (GR #1802). The
outage case is bounded by the outage's length, so it
is not a second full pull: the bound is the watermark
— the newest `updated_at` the repo's landed corpus
already stands at, read from the domain tables
themselves at the catch-up's start (the issues table's
standing maximum; the comments' landing is judged
against the same instant). No new store stands for
it: the corpus rows carry each record's own
`updated_at`, landed monotonically by the write side's
upserts beside the record's state, and the watermark
is a fact read off them. A gap pull asks the two
endpoints with `since=<watermark>` — the platform's
own delta parameter — walked by the same Link-header
form and counted the same way, and lands through the
standing landing unchanged; the manifest states the
bound it pulled under (the watermark read, the `since`
asked, the requests issued). The documents carry no
watermark and the platform states no delta for them,
so the gap form re-reads the set whole beside the
bound — three documents, three requests, counted in
the same manifest. The bound is inclusive
and the landing idempotent by natural key, so the
boundary records re-land harmlessly — the overlap is
the form's correctness margin — and the landing walks
the corpus in `updated_at` order, so an act
interrupted mid-landing leaves the watermark at a
record that stands. What the form does not close,
named: a hard deletion leaves no record to update,
and a gap comment whose issue stands outside the gap
is counted and lands nothing, under the standing
rule. The full re-pull (`--full`) stands as the
reconciliation of last resort for both, and where no
watermark stands — a corpus landed before the tables
carried `updated_at` — the catch-up refuses in plain
words and names it as the cure.

The catch-up carries the undated heal beside the
bound (GR #1917). A row standing without its stamps
— no `opened_at`, or no `updated_at`, in either
corpus table — has no key the `since` bound can
match: the bound asks by the very stamps that stand
missing, so a migration's carried corpus can stand
full of undated rows that no gap pull ever returns,
and every window count over them refuses. The
catch-up therefore reads eligibility off the tables
beside the watermark: each undated number is
re-read from the platform by number, regardless of
the watermark, and lands through the standing
landing in the same act — one counted request per
number, the leg stated in the manifest with its own
reconciliation (eligible, re-read, still undated by
number, absent-on-platform named). The write side's
upserts make the re-read safe: a null stamp fills
from the record, a standing stamp never moves.
Where every row stands dated the leg asks nothing
and the manifest states so — the class cannot stand
silently again.

The catch-up carries the divergence leg beside the
heal (GR #2478). The watermark form bounds the gap
by the standing corpus's newest stamp, and a
delivery lost while the serve stands dead defeats
exactly that bound: its transition's stamp is older
than the standing maximum the moment any later
delivery lands, so no `since` the catch-up can ask
ever returns it — and the close is the one
transition that draws no further delivery to carry
it in behind. The specimen stood on GR #2388: its
close answered 502 from the dead serve, the layer
held its item open, and no standing derivation
could see a state that had never entered it — the
domain reconciler holds no GitHub reader by design,
and the catch-up, run by hand, could not reach the
loss. The leg therefore reads the divergence
itself rather than asking under a bound: the
board's open set (the issues endpoint asked for the
open state alone, read whole) against the standing
rows. A number is divergent where the board holds
it open and the tables hold no row for it, or a row
whose `updated_at` the board's record has moved
past; or where the tables hold it open — in either
corpus table — and the board's open set does not
carry it. Eligibility is read off the tables and
the set, never guessed. The divergent land in the
catch-up's one populate, through the standing
landing: the board-open divergent from the set's
own records, the standing-open divergent re-read by
number in the undated heal's read form (a number
the platform positively states absent is named and
lands nothing), and a landed pull request's issues
row — where a comment delivery stood one — is
completed through the write side's issue upsert
where it still stands open against the closed
record. The manifest states the leg with its own
reconciliation in the heal's form: the standings
read, the divergent by number, the healed by
number, the absent named, and any remainder stated
by number — read off the tables again after the
landing, by the same read that chose the landings.
Where nothing stands divergent the leg lands
nothing and states so. The leg is the catch-up's,
and the catch-up runs on a standing cadence
(GR #2488): the deployment fires it every ten
minutes, unbidden, its runs standing in the
deployment's own record with their divergence
counts — so a loss inside a dead-serve window
stands divergent for at most one interval and a
run, not until a hand notices. The operator's act
stands beside the cadence: a hand can still run
the catch-up in the act it wants one, the cadence
being the same command unbidden. The full re-pull
stands behind the leg as the reconciliation of
last resort for what it names as its remainder.

The catch-up carries the relations leg beside the
divergence leg (GR #2870). A sub-issue relation
stands in no corpus record: the issues endpoint
states a parent's child count in its summary and
never the children, so no pull, bound, or state
read can state the relation itself — the layer
learns parentage from the `sub_issues` deliveries
alone. A delivery of exactly that event can be
refused while the serve stands dark in an adoption
cycle, and the platform does not redeliver: the
relation then stands on the board and nowhere in
the layer, silently, while a neighbouring relation
whose delivery crossed a live serve stands landed —
the specimen stood on GR #2861 and GR #2865, both
parented under GR #2709 on the board and parentless
in the layer a day later, GR #2867's parentage
landed minutes after the second loss. The leg
therefore reads the relation itself rather than
asking after records: for each candidate parent —
the board-open records whose summary states
children, and every parent the layer already
stands, the second set being what lets the leg see
a removal, whose parent may stand closed or
childless by the time it reads — the board's
sub-issue list is read whole, and the standing
parentage is read off the tables against it. A
child is divergent where the board parents it and
the layer stands it parentless or parented
elsewhere, or where the layer parents it under a
parent the leg read and the board's children no
longer carry it. The divergent land as the
deliveries that were refused: a `sub_issues`
delivery through the standing handler, carrying the
child's and the parent's records as the leg's pull
read them, so the write that lands is the write the
refused delivery would have made. The manifest
states the leg with its own reconciliation in the
heal's form: the standings read, the divergent by
number, the healed by number, a parent the platform
states absent named as absent, and any remainder
stated by number — read off the tables again after
the landing, by the same read that chose the
landings. Where parentage stands in agreement the
leg lands nothing and states so — agreement is
read, never assumed, because the relation stands
in no record the other legs carry. The leg is the
catch-up's, on the same cadence: a refused relation
stands divergent for at most one interval and a
run.

The catch-up carries the landing leg beside the
relations leg (GR #2869). A landing's card-to-PR
link is the verification entry, written in the
merge delivery's own transaction from the cards
the pull request's body names — its standing
reference lines and its `Partial:` lines. The batch
form names its cards in its commits: one PR
carrying several cards, its leg commits carrying
the cards at their subjects' heads. A batch
landing's body therefore names no card the merge
read can see, its delivery is received and
processed, and no entry stands — the specimen stood
on PR #2855, which carried GR #2760, GR #2851 and
GR #2857 and wrote no link for any of them, against
GR #2782 → PR #2784's standing link from its body's
`Closes` line. The leg reads the landing itself
rather than asking after entries: eligibility is
the merged pull requests standing with no entry at
all, bounded by the layer's own era — a pull
request merged before the repo's first standing
entry entered predates the link's machinery, and
its entry-less standing is the record's true state,
not a loss the leg may rewrite — and each eligible
landing is re-read from the platform, its own
record and its commits whole. The record read is
the pulls endpoint's — the pull request's own
record form, carrying the body and the merge
commit's sha; the issues endpoint's form of the
number states no sha, and the entries the leg
first wrote from it stood with the sha blank until
the read took the record's own form. The link is then
written from the two naming forms the landing
itself carries: the body's named cards through the
merge act's own entry act, and the commit-named
cards the body did not name through the same entry
act on the same key, the merge sha the board's
record states — so the batch form's link stands in
the same table, in the same shape, as the
single-card form's. The commit read's discipline
is the body read's: a card is named at the head of
a leg commit's subject (`GR #2760: …`), and a
number elsewhere — a trailing parenthetical, a
commit body — names nothing. The manifest states
the leg with its own reconciliation in the heal's
form: the eligible by count, the linked with their
entry counts, a named card no issue row stood for
named as missed, and any remainder stated by
number. A landing no read form names a card for
stands in the manifest's unnamed, apart from the
remainder — the read form's stated limit, not a
landing the leg lost. Where every landing in the
era stands entered the leg lands nothing and
states so. The leg is the catch-up's, on the same
cadence: a batch landing stands unlinked for at
most one interval and a run. The leg attempts a
bounded slice of its eligibility per run — the
newest forty, in merge order. The bound is the
cadence's own budget made explicit, priced by the
leg's first live cycle: the era's backlog stood at
216 entry-less landings, two platform reads each,
and the runner's 480-second bound killed the cycle
before anything landed — a leg that cannot finish
inside the budget lands nothing at all, which is
the one outcome worse than a stated deferral. The
slice's order is the leg's purpose stated as an
order: a landing's link is written when it lands,
so the newest are attempted first. The first
bounded cycle priced the opposite order — its
oldest-first slice stood 37-for-40 unnamed, the
era's early population naming no card in any read
form and, staying entry-less, holding the slice's
front forever with the batch landings behind it
never reached. The reconciliation states the
deferred by number, apart from the remainder,
every run — a deferred landing's standing is never
a silent one — and the steady-state inflow, a few
merges an interval, stands far under the bound.

Initialization is the setup act's (GR #1834). Where
a deployment declares `domain_init` in its
deployment.json, its stand-up names the act as the
remaining setup step, and the operator's
`signal populate` command performs it — the schema
stood on the deployment's Postgres database, the
domain layer's home, each watched repo populated
where it stands unpopulated, the read layer applied
— at stand-up and after. A declaration on a
deployment whose database is not Postgres is refused
by setup in plain words, before anything is laid
down, rather than honoured in part. Under
`--catch-up` the same command closes a standing
repo's outage gap in the watermark form above — the
operator's explicit act, and the deployment's
standing cadence beside it (GR #2488: the
deployment fires the catch-up every ten minutes,
unbidden, its runs standing in the deployment's
record with their divergence counts) — with `--full` beside it as
the re-pull of last resort. The serve's startup runs
no part of the act: the Author's sentence defines it
whole — the serve polls the state, its steps are
done, the page is ready — and it carries no repo
considerations beyond the deployment's exclusions.
An earlier form ran the initialization as the
serve's first act, before the endpoint served;
population is the one-time setup of a new server's
data, not a step of serving, and GR #1834 struck it.
Standing the capability up on the live deployment is
the cutover's act (GR #1769), not this build's.
