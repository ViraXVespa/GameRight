## The merge verdict: `gameright status pr-verify`

The verify-and-merge loop used to run as agent prose:
one named probe, a verdict derived by fixed rules, a
merge made or refused on that read. The shape audit
stated the procedure mechanical — the agent was
the careful executor of a deterministic read protocol
at token prices — and issue #729 mechanized it, in the
disposition shape of the attach-and-verify type case
(#717). The command derives the verdict; the skill
that carried the prose is reduced to invoking it and
keeping the judgement residue (conflict resolution on
the branch, which no verdict derives).

The reads are the connector's, saved as files — the
connector call is the caller's, and the command judges
what it is handed. Check state is one read: the GitHub
connector's `pull_request_read` method `get_check_runs`
for the PR (`--check-runs <file>`), beside the same
connector's read of the pull request itself
(`--pr-read <file>`). A read saved straight from the
connector's CLI judges the same as the bare payload —
the envelope is unwrapped one level. The legacy
combined-status route stands refused on this surface,
as it stood in the skill: its payload shape (a `state`
and a `statuses` list, no `check_runs`) is refused on
its face, with the artifact named — total_count 0 /
"pending" forever is an instrument artifact, never
evidence about a PR. An unreadable or misshapen read
refuses in plain words; no verdict is fabricated over
a read the command cannot parse.

The derivation is the skill's fixed rules, unchanged.
Runs repeat across pushes: dedupe by name keeping the
latest `started_at`, and read every run standing in
the newest cluster — two workflow families can carry
one name in the same second. Only settled runs count
as verdicts; a run in progress, including the glitch
shape (a conclusion standing on an uncompleted
status), is a wait, not a colour. An empty read is not
a state: it concludes nothing — unless the PR read
explains it, zero runs beside a conflicting PR being
the conflict's own shape, named as one. Mergeability
is stated as its own half, never folded into the
check colour: the verdict is the conjunction, settled
green AND mergeable, or NOT MERGEABLE with every
reason named — red (the failing runs named),
unsettled, conflicting, draft, or an unread half,
which certifies nothing.

On a red verdict the console also names why (issue
#1842), on its own line beside the per-check table.
For each failing judged check — a settled run whose
conclusion is not success, skipped, or neutral — the
line carries the check's name, its conclusion, and
the fail reason the source read states. The file
form reads that reason from the handed check-runs
payload and does not fetch another page: the run's
output title and summary, then its failure and
warning annotations, and where those are absent a
short tail of the run's output text. A run whose
payload carries none of those states an explicit
reason-unavailable line. The lines print only when
the verdict's state is red. A green verdict, an
unsettled read, an empty read, a partial read, a
conflict, and a draft print none, and the verdict's
own rules are unchanged.

Every run in the payload is accounted for (issue
#898). The lift from the raw payload is an explicit
projection, and a run it cannot attribute is named
on the verdict as a loss, with its reason: a record
that is not a check-run object, or carries no name,
is misshapen; a run carrying a head that is not the
PR read's head is a head mismatch — evidence about
another head, neither judged as this one's nor
dropped in silence (the lifted `head_sha` is spent
on this attribution); a run with no readable
`started_at` the cluster rule cannot place beside
the stamped runs of its name is unseparable. A
superseded run is no loss — its cluster's standing
run represents it, by the dedupe rule above. A
verdict computed over losses states the partial
read on its face and does not certify: the state
reads `partial-read`, NOT MERGEABLE, with the
remedy (re-read the check state for the PR's head
and re-run) — the read never reads cleaner than
its evidence. The sweep's per-head read inherits
the accounting: a head whose runs could not be
attributed reads `partial`, never `empty`, so no
cure is named over an unattributed read.

The verdict also carries a body scan (issue #787)
over the PR read's own text — the body, and the
comments where the read carries them. Twice on the
pack programme a body stating an issue's
non-closure in prose closed that issue on merge:
GitHub's auto-close parser reads a closing keyword
beside an issue reference and cannot read the
negation around it. The scan applies the parser's
own grammar — a closing keyword (close, closes,
closed, fix, fixes, fixed, resolve, resolves,
resolved) beside a `#N` reference, in either order,
with nothing but whitespace between — and flags any
hit on the verdict as a named section, naming the
matched text and the issue it would close. The scan
flags; it does not block: a deliberate close is
legitimate, and the flag is its record. Where the
close is not intended, the convention's form is the
remedy — the standalone Refs line carries the
reference, and the prose states that the programme
continues with no closing keyword beside any issue
number. Where the read carries no body, the scan
states itself unrun rather than passing
silently. The scan never moves the verdict's state.

After the merge — which stays a `gh` act, the
connector's surface not covering it — the same
command judges the landing from fresh reads: a PR
read standing closed with a merge instant is the PR
merged, and with `--issue-read <file>` the closing
issue's state is judged beside it (standing open, it
names the remedy: auto-close can miss; close it by
hand, with the landing note). The remote branch's
deletion is no connector read's field; the verdict
names it as the one remaining read, taken through
`gh`. The command reads only; over MCP it classifies
as a **read**.

The serve form (issue #1698) asks the signal serve
for the same verdict instead of handing reads:
`gameright status pr-verify --serve <URL> --repo
OWNER/REPO --pr N [--issue M]`. The Author's ruling
stands at its head — "PR watchers shouldn't be
polling at all... That's not how a signal system
works." The serve composes the verdict from the
journal (see the signal manual's pr-verdict read):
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
reads from the journal's issue movements; the
branch-deletion line stands as the judge words it,
deletion being the repo setting's mechanical
consequence of the merge the journal already
carries. Two states are the serve form's own,
because the journal states them positively: a head
with no settlement in the record reads `unsettled`
(the wait is the verdict — not an empty read, which
is a handed-read shape), and a PR the journal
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
journaled as a derived entry, its ground carried
in the entry — so the record cures itself once per
stale entry instead of each reader re-paying the
fallback. A check genuinely still running past the
bound re-reads as running and settles on its own
completion in the ordinary course. The seat's
route does not change: serve first, the one-read
fallback where the serve is genuinely unreachable.

The reason lines are the door's own read of the
source it already holds (issue #1842). The journal's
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

The refused-route guard moved with the payload
(issue #672, amended by #729): the skills store still
refuses any bundled skill that names the legacy read
except to refuse it, and now judges the new shape —
verify-and-merge must stand bundled, naming the
command and the canonical read, and the refusal with
its symptom must stand on the command's own surface,
so neither surface can retire it by deletion.
