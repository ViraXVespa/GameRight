## The merge verdict: the serve form and the derived form

The serve form (issue #1698) asks the signal serve
for the same verdict instead of handing reads:
`gameright status pr-verify --serve <URL> --repo
OWNER/REPO --pr N [--issue M]`. The Author's ruling
stands at its head — "PR watchers shouldn't be
polling at all... That's not how a signal system
works." The serve composes the verdict from the
layer's record (see the signal manual's pr-verdict read):
the PR's own movements, judged through this same
judge, in this same output form — so the two forms
cannot differ by door, and the seat spends no GitHub
API on the asking. The watch forms stand refused on
this surface: `gh pr checks --watch`, `gh run watch`,
and polling loops of repeated handed reads are not a
slower door to this verdict but a route around the
layer, drawing the shared account budget the layer
exists to spare. Where the serve is genuinely
unreachable, the fallback is one read per verdict —
the file form over handed reads — never a watch loop.
The landing half rides the same
composition: a merged record dispatches to the
landing verdict, and a named closing issue's state
reads from the layer's issue movements; the
branch-deletion line stands as the judge words it,
deletion being the repo setting's mechanical
consequence of the merge the layer already
carries. Two states are the serve form's own,
because the layer states them positively: a head
with no settlement in the record reads `unsettled`
(the wait is the verdict — not an empty read, which
is a handed-read shape), and a PR the layer
carries no movement for reads `unknown`, never a
silent green. The file form stands untouched beside
it — the watcher's reconcile fallback hands reads
to the same judge through it.

The record itself carries one lag the seat's
fallback used to pay per reader: a check whose
completion event never lands stands unsettled in
the record indefinitely, and every verdict over
that head repeats the wait. The layer cures it
itself (issue #2446): a check standing unsettled
past the staleness bound (10 minutes, priced
against the board's standing run durations) while
its head's sibling checks stand settled triggers
one live re-read of the head through the standing
live-checks route, and the re-read's result is
written to the layer as a derived entry, its ground carried
in the entry — so the record cures itself once per
stale entry instead of each reader re-paying the
fallback. A check genuinely still running past the
bound re-reads as running and settles on its own
completion in the ordinary course. The seat's
route does not change: serve first, the one-read
fallback where the serve is genuinely unreachable.

The pull request's own carriage carries the same
lag in three further shapes, and the layer cures
it the same way (issue #2535): a row that names no
head (the head-carrying delivery never landed —
the row reads `unknown` however long it stands),
a pull request the layer holds no row for at all,
and a row whose verdict stands settled green while
its state still reads open (the merge movement
never landed, so the landing never confirms). Past
the lag bound — 10 minutes from the row's first
standing movement for the headless shape, 10
minutes from the settlement for the state shape,
and no bound for the absent row, where the read
itself is the asking — the serve re-reads that one
pull request live once, through the standing live
route, and lands the record as a derived record
through the standing upsert, guarded to the
lagging shape the read judged; the verdict then
composes again from the cured record, and the
answer's lines name the cure. A failed live read
leaves the composed verdict untouched. The cure
fires once per lag: the landed record carries the
head and the state as they stand, so the next
reader composes from the record itself. A verdict
that carries the cure's line is a cured verdict; a
verdict without one is the record's own word at
the read's moment — the answer states which, so a
reader never has to guess how fresh the record
behind a verdict stands.

The reason lines are the door's own read of the
source it already holds (issue #1842). The layer's
run set carries the reduced facts — name, status,
conclusion, suite — and no check output, so the
reason does not ride the composition, and the serve
form does not poll GitHub to fetch one. The verdict
stays the one judge's. Where the answer carries a
`reasons` list, each failing judged check the table
names prints the reason that list states for it
(name, conclusion, and text); where the answer
carries none, each such check prints an explicit
reason-unavailable line. The asking still spends no
GitHub API.

The derived form (issue #1812) removes the seat's
door choice itself. The Author's direction stands at
its head: the watcher "should dynamically change how
it reads depending on whether or not the operating
surface is opted in to the signal chain." With no
door named — no `--serve`, and the ask carrying the
serve form's target (`--repo`/`--pr`) or nothing at
all — the command derives the door from the surface's
own standing state: a signal deployment in the
surface's discovery place (the directory
`$GAMERIGHT_SIGNAL_DEPLOYMENT` names, else the guided
form's default `~/signal-deployment`) whose
`deployment.json` declares the serve's endpoint, and
whose serve answers its health route at the read's
moment. Enrolled, the verdict is the chain's
composition, asked at the derived endpoint through
the serve form itself; not enrolled — no deployment
stands, or its serve does not answer — the verdict
is the file form's over the handed reads, its
refusals unchanged. The derivation runs fresh on
every invocation and keeps no state, so a surface
crossing enrollment — a deployment laid down, a
serve started or stopped — changes its next read's
door with no restart and no configuration act; the
verdict's fields carry the outcome as `enrollment`
(`enrolled` / `not-enrolled`) whenever the door was
derived. A door the caller names itself — `--serve`,
or reads handed with no chain target named — stands
as the caller's own act and is judged exactly as
before, unmarked: the reconcile fallback's handed
reads are evidence handed to the judge, not a
selection the command second-guesses.
