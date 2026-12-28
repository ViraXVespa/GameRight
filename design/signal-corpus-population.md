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
