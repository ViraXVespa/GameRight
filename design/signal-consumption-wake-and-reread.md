# Consumption: wake-and-reread (GR #1768)

Status: current plan
Read when: signal — Consumption: wake-and-reread (GR #1768)

The domain layer's consumers stand in
`domainconsume/`, in the one form this layer has: a
consumer LISTENs on the design's channels (the
state-change channel `gameright_domain`, and the claims
channel `gameright_claims` beside it), a notice wakes
it, and it re-reads current state through the read
layer's standing views and acts. There is no cursor to
keep and no interval to poll on — the notice names the
row it announces, the state stands current in the
tables, and silence wakes nothing: a consumer with
nothing pending does nothing. This is the form GR
#1757's intent names — the wake is the standing act,
organized around no backend's bound, with no pushless
refusal standing anywhere in the layer.

The board router's question — who a board event
reaches — is a query over the domain tables: the
holder join reads the issue row's claim columns
through the standing views, the owning desk reads from
the assignments table's relations, and a delivery is a
row in the outbox (the `deliveries` table), written in
the router's own transaction. A claim movement reaches
the holder's desk on a take and the owning desk on a
release; an issue standing closed routes a
prerequisite delivery to each dependent the closing
frees; a pull request's standing reaches its worker's
desk on a merge and the owning desk otherwise. The
landed derivation's disciplines stand carried whole:
the default (an unheld issue's event is addressed to
the owning desk and reads as defaulted in its own
refs — `routed: no-holder`, the join
`no-holder-fallback`), the refusal (a derivation
yielding an empty desk refuses by name and writes no
row), and dedupe (a re-route of one movement finds its
row standing undelivered and writes no second). A
comment is not state in this layer and derives no
routing; a desk that wants merge deliveries states a
wiring condition.

The reconciler's successor corrects the divergences no
signal announces — the cross-row standings the
schema's constraints cannot state. Its set is closed:
a claim held by a worker who stands finished (the
finish itself clears claims since GR #1823 — the
branch stands as the guard for the roads that
remain), a Job standing open under a finished worker,
a worktree entry standing taken whose Job stands
finished, a resource entry standing started under a
finished worker. A wake runs one pass; each
correction is a state write in the pass's own
transaction with its notice fired inside it, and the
pass's result names every correction with its ground.
The corrections persist as they occur — the noticing
below. A pass finding nothing writes nothing. The
per-issue polling half —
the whole-pool replay against GitHub — has no
successor: the relation events arrive as signals, and
no consumer in this layer holds a GitHub reader.

The wiring consumer's act stands as data: a `triggers`
row whose config names a watch (a standing view's row
by its natural key, and a field's expected standing)
and a delivery (the desk, kind, and summary the firing
announces in the outbox). A wake re-reads each standing
condition; where one stands met and unfired for that
standing, the consumer fires — the outbox row and the
trigger's success stamp in one transaction, the fired
standing recorded on the trigger's config so the same
standing never fires twice. A failed firing is a
`trigger_fires` row carrying its error, the success
stamp left unwritten so a later wake retries; a pass
that matched nothing records nothing.

A condition stands on its row through the arming act
(GR #2045): the write side's `trigger_arm`, reached as
`gameright signal trigger-arm`, states the config on
the named row in one transaction, its notice waking
the consumer like any write's. The config is judged
before anything is written, by the one judge
(`triggerconfig` — the same judge the consumer
refuses by), the watch's field judged against the
standing view's own columns: a malformed config is
refused in plain words and no row is written. A
re-arming that restates the standing watch and
delivery keeps the row's fired standing; a changed
watch or delivery states a new condition, its stamps
fallen. The consumer judges as it reads: a config
standing malformed in the table is refused per row in
plain words — a `trigger_fires` row naming the
defect, the refusal stamped on the row's config under
the config standing's fingerprint so it stands once
per standing — and the pass continues over the
remaining rows; no malformed config stands as a dead
pass or a silent unarming. The triggers table serves
two machineries, and the distinction stands stated:
the producers' rows (their receipts — name, success
stamp, failure rows) carry no watch and are not this
consumer's, while the condition rows are; a producer
row's empty config is its standing form, not an
unarming. With no watch named, `trigger-arm` is the
armed state's read: every row's condition or bare
standing, one line each.

The seat-refill loop (GR #1826) closes the path the
three consumers left open — from a worker's finish to
the refill of its seat, which until this build stood
prod-driven. The refill consumer wakes on the domain
channel; a notice naming a workers row that stands
finished is a freed seat, and the cycle draws the next
prepared grouping for the freed seat's desk and for
the line its finish closed — the door and the resource
gate standing on the Job the finish closed. The draw
is triage's product (the Author's settlement,
2026-12-22: prepared grouping assignments as part of
triage): a grouping is authored once on the board —
an umbrella issue whose sub-issues are its members —
and the layer derives its grouping view from that
record in the chain's standing one-way form
(`standing_groupings` in the read layer;
`staged_grouping` and `assign_grouping_in` in
`domainassign/`). One source of truth, per her
ruling on the revision: no grouping is authored in
the layer, and no loose card is drawn — the draw
takes the first grouping standing for the desk in the
record's order, whole: every member standing open
claimed, a tree per member, the line's gate taken
once, a Job per member, the members' acts standing or
falling together. Its readiness is read off its own
record: an umbrella carrying triage's unready naming
(the label `grouping:unready`) stands unready, and
the refill names it and fills nothing past it —
unreadiness is triage's unfinished work, never the
refill's discovery. A waiting seat is a worker under
the desk standing open, holding no open Job and no
claim, seated in standing order, one refill per freed
seat. The outcome stands as a delivery in the outbox,
addressed to the desk: `seat.refilled` (the seated
worker, the grouping, its members, their Jobs, their
trees) or `seat.unfilled` with the reason named — no
seat waiting; no grouping standing for the desk; the
head grouping standing unready; the reserve held (the
cap's last seat refills only when the grouping stands
priority, by the board's priority vocabulary standing
on its umbrella or any member); or the draw's own leg
(the desk's holds at the cap, a member standing
blocked or otherwise unclaimable in its own right, a
member's preparation incomplete — the member named,
and nothing filled past the grouping — no gate entry
standing, a concurrent take). The relay's parked
state composes by its standing form (GR #1821): a
closing worker carrying the relay flag triggers no
refill, and a parked worker is never a candidate. A
re-wake of the same finish dedupes against the
standing outcome row; a finish no desk's relation
names writes no row and stands named in the cycle's
result. The loop is notice-driven like its siblings:
a finish whose notice no listener stood for leaves
its seat to the desk's hand.

The draw keys on the observed finish beside the
written one (GR #2180). The Surface Monitor's
derivation states a seat's finish in the surface
member — a finish derived under the design's
death-detection terms, standing in
`standing_surface_observations` — while the seat's
row may stand open forever: a finish the machinery
never wrote is still a freed seat, and the loop
whose whole job is refills does not wait for the
row to say so. The join is the read layer's one
stated join, by name: the standing view's finished
member joined to the workers row the name carries,
the row standing open. A finished observation's
landing fires the loop's wake — a schema trigger on
the observations table, in the presentation
trigger's idiom, carrying the domain payload for
the finished kind alone — and the cycle it wakes
runs the sweep in the same transaction: every
finished member standing for an open row, read
whole at the cycle (so a notice missed while the
consumer stood down is discharged by the next one),
judged by the draw's own standing judgments whole.
The dedupe keys on the span the finish ended, on
both paths — the open row's standing span for the
observed finish, the last span the row stood open
under for the written one — so an observed finish and its
later written twin draw once, whichever the cycle
answers first; the outcome's refs carry the ground,
which path's finish freed the seat and, on the
observed path, the observation's own key. The close
itself — folding the observed finish into the row —
is the machinery close's join (GR #1951), a sibling
this loop does not wait on: the draw reads the row
as it stands and leaves it standing.

The page is a consumer in this same form (GR #2687).
The page cannot LISTEN — a document in a browser holds
no ear on the layer — so the serve holds the page's
push channel for it: a server-sent-events feed
(``GET /wake``) standing open in the serve, carrying
wakes and nothing else. The serve's ear for the page
is the ear it already stands: the presentation
refresher LISTENs on the presentation channel, and a
refresh that completes whole publishes its generation
to the serve's wake hub after the public composition
is stored; the hub hands each subscribed page a wake
frame naming that generation, and the page answers
with its standing conditional re-read of the composed
document — the view the serve composes for it (GR
#2680), never a fuller state the page would filter.
The wake is struck on the refresh's landing, not on
the raw notice: the notice fires at the write's
commit and the composition lands after, so a wake
struck on the notice would send the page to re-read a
generation that has not moved, and nothing would wake
it when the composition lands. No second ear stands
in the serve for the page's sake. The poll the page
stood on before this leg is its named fallback, on
one condition: the push channel cannot stand or does
not stand — a client carrying no EventSource, or the
channel in its error state on the path between the
page and the serve. While the channel stands open no
interval fetch runs; on its failure the page's
standing conditional poll runs until the channel
reopens, and a page on the fallback reads as one whose
wake channel stands closed and whose poll stands
running. The deployment's own small page (the serve's
``/``) stands on the same form against its own origin.

What this build does not carry: the live deployment's
cutover (GR #1769 — no live consumer is swapped and no
live database is touched here; standing the
deployment's processes over onto these forms is the
cutover's act), and GR #1730's ingress route, which
stages from this build and the write side.

The landing consumer (GR #2188) is the CourseConsumer's
form turned on the landing's last hand act — the
emergency lane's first, and, on the Author's widening
of the build, every PR's. It
stands on the domain channel and the wake channel, and
on a wake it re-reads the standing open pull request
rows whole — the rows are the ground, as the disposal
consumer reads its pile. Each row is gated cheaply on
the read layer's own verdict (`pr_verdict`: settled
green on the row's standing head, judged from the
checks the write side lands on the row); a row the
gate turns away is counted, not acted on, and its next
movement wakes a fresh read. For each row passing the
gate the consumer executes the standing landing act
(`gameright watch land`) once per standing ground —
the ground fingerprinted by the row's head and judged
check set, held in the cycle's memory, so a burst of
notices over one standing green head cranks once. The
durable dedupe is the act's own: its statement stands
on the PR's face per head, and a consumer restarted
against a ground it already cranked meets the act's
already-stated stand-down. A crank the act could not
answer is not marked — the next cycle the ground's
movement wakes retries it. The consumer adds no
judgment of its own: the layer's verdict is its gate,
the act's board read is the proof, and the merge is
the act's, never the consumer's. Its limit is the
layer's: the pull request rows carry no link to the
card a PR serves during flight, so the emergency mark
is read by the act from the board (the PR's named
cards and their labels), not from layer state — the
layer gates on green alone, and the act's board read
carries the rest of the judgment whole.

The condition route (GR #2893) is the route out of
the noticing derivations, in the same form. The
conditions family pictures a course's death
(`died-unexpectedly`), a course's silence past the
standing hour (`open-course-silence`), and a pull
request's red standing unread past the standing hour
(`pr-red-standing`) — and a derivation no actor is
charged from is a dead end: the route is from the
database to the thing that needs to act on it, the
owning desk, through the chain's own trigger form,
and no leg of it addresses or passes through main.
The ConditionRouteConsumer stands on the domain
channel and re-reads the standing routed kinds each
cycle; for each instance it derives the desk that
owns the work — a worker's desk from the standing
workers composition, a pull request's from the
relations that own its repository — and writes that
desk a delivery, the chain's standing charge: kind
`condition.routed`, the condition's own ground as
its summary, the act it carries stated as its ask,
and a source key composed from the instance's
identity, against which the charge dedupes whole —
one instance, one charge, and a re-standing instance
(a new since) charged afresh. A worker no record
assigns to a desk earns no delivery; its instance
stands counted in the cycle's result, its naming in
the conditions the layer's record of the defect. The
route sets no bound of its own: it reads the
conditions as they derive. Its kind set stands
declared on the consumer; a kind joins it by its own
course's declaration, as worker-silent (GR #2778)
will when its branch lands. The boot recovery's
courses half is this same derivation read in its
one-shot form in the recovery's act — after the
units stand restored, the recovery charges each dead
course's desk through the route, deduped against the
standing consumer's charges by the same source key —
so the machinery never again stands green over dead
work with no act taken.
