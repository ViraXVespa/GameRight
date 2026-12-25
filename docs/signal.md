# Signal: the movement-signaling module

For teams running several agents at once, whose coordination
otherwise depends on someone noticing movement, remembering it,
and relaying it to the seat it belongs to. The signal module
watches the movement that already happens in the systems of
record — GitHub issues, PRs and CI, the GPU queue, worker
runtimes, the gates registry, a review surface's flags — and
pushes the right signal to the right seat at the moment it
happens.

The module is **excludable**: it ships as its own distribution
(`gameright-signal`), core never imports it, and an install
without it simply has no `signal` group. A solo developer in a
single session needs none of it and pays nothing for it.

Two generations stand in this module. The signal system a new
setup stands up is the **domain system**, the current
generation: a deployment declares it with `signal setup
--domain-init` on a Postgres database, the operator's
`signal populate` initializes it, and `signal serve` runs
the domain serve ("Setup is a shipped surface" and "The domain
serve" below). The journal form the commands and sections
below describe is the **prior generation**: its serve stands
whole as its own composition and its own process, the old
system's remaining home, in the deployments that have not cut
over.

```console
$ gameright signal setup --root DEPLOY --repos OWNER/REPO
$ gameright signal serve --deployment DEPLOY
$ gameright signal publish worker.started --summary "..." --url http://HOST:PORT --token TOKEN
$ gameright signal emit started --worker ID --issue OWNER/REPO#NNN --line "..." --deployment DEPLOY
$ gameright signal tail --deployment DEPLOY
```

Two of those commands report movement, and they are not
interchangeable — which one is yours depends on where you
sit:

- **`signal publish` is the outside form.** An agent on
  another machine reports through the endpoint
  (`POST /events`, or the CLI with `--url` and the
  deployment's one publish token). Surfaces share that
  bearer and name themselves with `--desk` and `--worker`;
  the server stamps ingress from the token it accepted.
  If you do not share a disk with the deployment, this is
  your door — the only one that reaches the journal.
- **`signal emit` is the deployment-local wrapper.** It
  appends one record to the deployment's emissions file,
  which the deployment's own adapter then carries into the
  journal. It assumes a shared disk with the deployment —
  the file it writes lives beside the deployment's
  configuration — so it serves the desks a deployment's own
  host dispatches, and no one else.

<<<<<<< HEAD
## Presence is automatic

A desk stands on the board by being in the chain — there is
no enrolment or provisioning step for it to miss. Each door
into the journal guarantees a desk name for the worker
activity it carries: the endpoint stamps a worker event
that names no desk with its publisher's own agent name;
the runtime's observed path reads a worker's desk from its
lineage root, where a deployment's declared map names it
where it speaks and the lineage's own presence key — its
root's agent id — stands where the map is silent. A desk
the fold has never seen draws under its own name with a
spare shade: presence first, naming as a convenience over
it.

What configuration may do is the reverse direction. A
deployment may declare a **view scope** (`view_scope` in
its configuration): the desk names a viewer may narrow
its view to. The state form's answers carry the scope for
the viewer to honor; undeclared, the view is the whole
house — every desk, every worker, at all times. Scoping
hides; it never gates presence, and the record itself is
served whole either way.

The record's desk set itself is declared, not derived
(GR #1436). The desks with chats in the house — the
reader's census standing — stand in every record whole,
working or not: a desk whose last worker finishes stands
drawn, empty, and the counts' desk figure is the set the
page draws. Automatic presence composes with the
declaration, as above: a foreign desk stands on its
workers' lifecycles. A name carried by no lifecycle —
machinery, whose standing is the chain's as points, or
a specimen's stamp — keys no desk at all; its workers
fold under their own name and stand in no desk's list.
The view scope's sibling is not the viewer's to honor at
all. A repo GitHub reads as **private** is censored at the
serve layer (GR #1471): the deployment's privacy marks —
derived from each repo's own visibility by `gameright
signal privacy`, refreshed on the census rhythm, never a
hand-kept list — name the marked repos, and every read
form's answer (`/state`, `/feed`, `/tail`, and any
derivation of them) passes through the censorship before
it is sent. One read refuses instead of censoring: the
pr-verdict read below, whose answer is a marked repo's
content in derived form and cannot be censored piecemeal. A marked repo stands present as a censored
entry: its name reads as the marker, its items carry the
standing censored title, and none of its content strings —
titles, bodies, comment text, branch names — leave the
server, while its event kinds, moments and counts stand.
The stored journal is untouched, so the censorship is a
serve act alone: a repo the Author makes public serves
whole again with no data cure, and a repo made private is
censored from the first serve after the marks refresh. A
deployment with no marks file serves as it always has.

## The journal is the record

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

A worker's **door** — a door of the carried map
(`design/routes.yaml`), the door the work's address
resolves to, the deconfliction line it was dispatched
along — rides its lifecycle emissions as the `door`
field (#1157, re-derived by #1229), in the `phase`
field's form. For a long while the journal carried no
door at all (#1080): no event field, no reference, and
no brief line stated the door a worker was dispatched
under, and the one dispatch fact the record did carry —
the issue — groups nothing (across the live journal at
that read, exactly one issue had ever carried more than
one worker, and it carried them in sequence, never
standing together), so the board drew no door/job
groupings rather than inventing them. The supply that
first cured it (#1157) carried a substitute: the dispatch
batch's own name, stated by the dispatching desk in plain
words and bound to nothing in the map, so the groupings
banded workers under names no system declared. The
re-derivation binds the field to the map, in the form
the system's other addresses take: the dispatcher states
the door — its name, or the `door.job` address the work
was dispatched under — and the dispatch/finish wrapper
(`gameright signal emit started --door ...`), standing
in the work's tree, resolves the statement against that
tree's carried map before it rides the record. A
statement that resolves rides as the door alone, in the
map's own spelling — an address's job half is checked
against the jobs the door declares, never asserted past
them. A statement a standing map does not declare — a
door it does not carry, a job the door does not hold, a
map that cannot be read — is refused in plain words at
the entry and nothing is written, as a phase outside the
loop's four steps is refused. Where no map stands over
the wrapper, the statement cannot resolve: the emission
lands carrying no door, and the act's own lines state
that the door was not carried and why. The name's form
stands under the envelope's grammar at every entry — at
most 120 characters, a single line, no control or format
characters — and the envelope guards that form only: it
holds no map, resolves nothing, and carries the resolved
door verbatim. The script reader derives the field at
the spawn join where the worker's brief states one — a
`Door:` line in the brief's opening block, the block
that carries its task line, stating the door in the same
resolved form — under the same safety screen as the
label and issue-reference derivations: a brief stating
no door yields no field, and nothing infers one. The
field is optional and additive — an emission without
one is complete as it stands, and a door-less event
canonicalizes exactly as before. One standing is named
plainly. The live deployment's carry rides its package
upgrade in the release flow (#1139), the gate the phase
field's carry rides: the desks' emit form writes the
door into the emissions record now, and the deployment's
readers pass it into the journal once the envelope they
run holds the field.

The board draws the groupings the supply names (#1162,
the step #1080's landing record denominated): a desk's
workers stand banded by their standing door in the desk's
own column — a labelled sub-band per door standing in
that desk, its workers under their line, the door's name
in plain words as the map declares it. A worker's
standing door is the door stated on its open lifecycle,
in the phase field's own form — the newest statement
standing, a door on a closed lifecycle history, and a
settling worker ungrouped for its one settle render, a
placement, not a claim. Where a worker stands under
more than one door at once, the band it stands under is
the door its newest open lifecycle names — the same
newest-statement rule the phase read uses. There is no
derived door: the board groups by the resolved door the
supply carries or not at all, and a worker carrying no
door stands ungrouped in its desk's column, each under
its own number tag — for every worker dispatched before
the supply resolved one, the absence is the record's,
stated, not papered over.

The composition is denominated: door is the dispatch
structure, phase is the work's step, so the grouping is
by door first and the phase distance composes within the
door's band. A door's place in its desk derives from its
earliest standing worker's standing order — start, then
id — its name breaking a tie, never from arrival; within
the door, the column stands in the loop's order, Gather
nearest the desk and Prove farthest, the slots ordering
within a phase; and the ungrouped stand after the named
doors. Grouping is per desk: two desks may carry doors of
the same name, and each desk's band is its own. The
banding stands inside the fit's law — the tree scales
whole, no scroll at any density, a place deriving from
identity, never arrival — and the band's label stands in
layout room of its own at the band's head. At the
legibility floor the labels thin in the fit's standing
order, with the desk face lines at 0.62, the prose-like
extras; the banding itself is a place, not text, and
stands at every scale, as do the names, the number tags,
and the PR/CI discs the floor protects. A grouped
worker's flyout names its door in plain words. The doors
standing in the live journal under the first supply's
form are the record's history — batch names, carried as
they were stated; the resolved form rides the release
flow from #1229's build, and the groupings draw under
the map's doors as the resolved supply reaches the
journal.

Within a column, each group of workers — one band of the
composition above, an empty slot standing in its band as
an entry among the workers — arranges by the Author's
**stacking law** (#1177, her rendering of 2026-12-18:
"Here's a vague rendering of how the workers should
stack depending on their count"). The law governs the
arrangement inside a group, never its membership or its
order: the composition decides who stands in which group
and in what order within it, and the workers fill the
group's drawn positions in reading order — top row
first, left to right — in that standing order. The rows
for a count stand as drawn, and as measured off the
drawing by the batch seat (the measurements stand on the
issue's face): 1 → [1]; 2 → [1,1]; then balanced rows at
the drawn widths — width 2 through 6, width 3 for 7–9,
rows descending and differing by at most one — giving
[2,1], [2,2], [2,2,1], [2,2,2], [3,2,2], [3,3,2],
[3,3,3]; at 10 the taper [4,3,2,1]; at 11 the taper with
its last row doubled, [4,3,2,2]. Every row is centered
on the column's axis — the drawing's horizontal law,
exact under measurement — stepping across by the page's
slot measure and down by its worker pitch. Counts past
11 extend provisionally, as recorded on the issue's
face with the question routed to the Author: the width
steps up as the families grow, rows balanced descending
as in the 7–9 family. A door band's label stands at its
first group's head, centered on the column's axis. The
GPU lane's standing work is not a worker group — its
tenant and staged jobs are points, not worker triangles
— but it is arranged by this same law (GR #1344, the
lane's congruence): the tenant first, then the staged
work in queue order, in the law's rows for their count,
centered on the lane's axis, stepping across by the
lane points' own label measure and down by the shared
pitch, the lane's head dropping to its first point by
the desks' drop. The stacking stands
inside the fit's law as the banding does: the tree
scales whole, in both states of the tiles' subpanel,
and an arrangement is a place, standing at every scale.

The **level of detail** is a function of the view whole
(GR #1344, stage 4 of #1336): the fit's scale and the
reader's zoom together — the effective scale — read
against the one threshold table (the prose-like extras
at 0.62, the tag length and the per-phase motion at
0.45, the glanceable core at every scale). Zooming into
a deep-fitted tree restores the dress the fit had
thinned; zooming out sheds it; and no zoom ever moves
a place — within a standing layer set only the dress
changes. What changes the set re-deals: a depth change
and a layer switch are new sets, and the dealing
re-forms around what stands, every connection
re-resolved from the live record with it. The settings
surface carries the layer switches beside the depth
bar: **Triggers**, **Lanes**, **Boards**, **GPU chain**
and **Job holders**, in the surface's switch form. The
defaults are the Author's (GR #1464): every layer off
by default except the lanes — a fresh view stands the
Orchestrator and the workers alone. Triggers off, no
trigger point stands in any home — desk, lane, or
root — while the homes stand; lanes off, the GPU block
does not stand and the dealing re-forms without it.
The GPU chain's own switch stands in series with the
lanes switch, separate from it: the chain stands only
when both stand. A board stands as its desk, and the
boards switch governs that standing: depth still
organizes what stands when boards are on, but standing
is the switch's — boards off, no desk node stands, the
desk's workers stand at the root as the main desk's
workers do, and the desk's homed trigger points stand
down with their home. Job holders take their own
switch: off, a holder is not drawn as a worker and not
drawn at all, and the counts' separation is untouched.
Read-only workers carry no switch: they stand wherever
worker forms stand, the default view included — on by
default, in GR #1455's distinct form when that build
lands.

The lane's head stands **congruent** with the rest of
the graph (the Author's direction, GR #1344): the
place-head form — a square in the lane's own colour,
desk-sized, its name centred beneath it — dealt by the
same rules, organized the same way, toggling as a lane,
at home at every depth: its head at the desks' depth,
its work at the workers'. Two forms complete the
scene's grammar in this stage (GR #1408): a **job
holder** — a worker identity whose standing comes only
from machinery, a queue job still running — draws as a
**diamond** in its desk's colour, so a triangle is a
seat and a diamond is machinery, separable at a glance,
and the drawing's triangle count is the header's
worker count by construction; the legend names the
form and a holder's card names it a job holder. The
**head** — the house's agent surface under its own
name, **Muse** for this house (GR #1461) — draws as
the **circle** its table has always named, dark with
its light edge, so root, convening, and desk stand as
three distinct forms. And
the state answers' **view scope** (GR #1323) is honored
in the drawing: a desk the scope does not name does not
stand — in the scene, in the counts, in the tiles —
while the record is served whole, the fold untouched,
and the frame (the head, the lane, the chains standing
as the chain's own, attached to the chain and parented
to nothing drawn — GR #1461) stands as it stands, the
frame being the house's, not a desk's.

The board's **current-work view** (#1081, the Author's
direction: "There's no way to view what's currently being
worked on. That should fit in those panels as well")
stands with the board's panels, first among them —
directly under the tree, above Waiting and Landed in the
last hour: the panels read in the page's tense order, the
present before what waits and what has landed. The panel
lists each **open** worker's work in its plain line — the
worker's own viewer line where one stands; where none
stands, the reference its record carries, standing plainly
as the reference it is; where neither stands, the face's
plain fallback — and each entry names its worker's desk
and its phase, the phase the board reads for it in the
two kinds stated for the phase. The open set is
the whole list: a finished worker dissolved into the work
it did and stands nowhere in the view, as nowhere on the
board. Entries stand in the board's identity order —
desks in their table's order, workers by start then id —
and the list caps where the Waiting list caps, the rest
counted on its face.

A worker's standing **tag** — the little label beside its
node — is the bare number of the reference its record
carries, `#NNNN` and nothing else (the Author's word,
#1179: labels are "just being #NNNN labels"). Where no
reference derives, the tag stands empty: the gap is shown
as a gap, and no label or title fragment stands in the
tag's place — the worker's label and its work's title
stand in its flyout and in its current-work line, where
prose belongs. A queue job's reference derives from the
job record's own stated issue where it states one, in the
same form; the job's title is never mined for one. And
one piece of queued work is one item however many of the
queue's surfaces carry it: the feeder's movement and the
queue poller's catch-up key by different job identifiers,
and both name the feeder entry the work was staged from,
so the fold keys a job by its feeder entry where a
movement carries one — one job, one standing entry, and
the lane reads it as the tenant it is, never as its own
staged twin.

The board's **movement figures** (#1081, the same
direction: "issues per hour/prs per hour. Things like
that.") stand as their own row of monitors in the
tiles' subpanel: rates the journal states from its own
events, and from nothing else. The counted kinds stand
stated — an issue opened, a PR opened, a PR merged
(a landing), a worker started, a worker finished — and a
figure the journal cannot state from its own events is
not shown. The window is stated, never silently
chosen: the figures read the **last hour**; when the hour
holds no counted movement at all, the row reads the
**last day** together — the served feed's own tail — so
the row always speaks of one window, and every figure's
label names its window in plain words. A rate over the
day is the day's count divided by its hours, stated to
one decimal where it is not whole. An empty journal
states no figures at all: the board says the journal is
empty, and a row of zeroes would read a stillness into
silence. Neither the view nor the figures adds an
emission or a field — both are reads of the journal as it
stands.

The board's **bottom panel** (re-derived by the page
batch of 2026-12-18, #1167, from the Author's finding:
"And the bottom pannel has 19 UI items, none of which
are where they belong") carries only what the spec
names, in the dock's order: the **tiles' subpanel**, the
legend's colour chips, and one **control bar**. The
tiles live in the subpanel (the Author's corrected
#1165, the same day: "It's not entirely accurate to say
they should be removed. The tiles should live in an
expandable subpanel control at the bottom of the
screen"): both rows stand housed in it whole — the
monitors row (the standing desks, the open-set workers,
the moving and the waiting among them, the viewers the
feed itself counts where the envelope states it, and
the GPU channel's state) and the movement figures'
row — and the subpanel stands collapsed in the page's
standing form, so no tile row stands on the page; the
counts stand behind the subpanel's control, expanded
by the reader's act. The control bar carries the depth
bar (the writeup's three depth levels), the Animations
toggle (the writeup's settings control), and the
subpanel's own control, a toggle in the bar's own form
named for what it houses. Desks, Workers and Moving
drill into the tree at their depth from the subpanel;
Waiting, Viewers and the GPU state are reads — the
Waiting section stands in the page's order in its own
right, and its tile counts it, never gates it. Throwing
the subpanel's control re-fits the tree to the area the
panel's new state leaves, so the fit — the whole scene
at phone size, no scrolling in either direction — holds
in both states of the panel.

The **panel system** (GR #1351, the Author's correction
of 2026-12-19: the three monitors were merged into one
monitor instead of standing as three independent
monitors inside one Agents panel, and the panel system
around them was lost with the merge). The dock's strip
holds several **monitor widgets**, differentiated by
their colour stylings, and each widget opens its own
**panel** — the panels are different surfaces, not one
panel with sections. The **Agents panel** carries the
three monitors — Users, Desks, Workers — standing
independent, each with its own counter and its own
chart; the movement figures stand housed under them.
The **Work panel** carries the work in hand. The
**Board panel** carries the restored board views
(below). The **Triggers panel** carries the triggers
view, last in the panel family. The choreography: the
Agents widget's face is a monitor's widget — the
selected monitor's name, count and trace in its colour,
the Desks monitor standing as the face before any
visit; inside the panel one monitor stands selected,
its background slightly different; a tap on another
swaps the selection; a tap on the selected expands it
to fill the panel, its chart labelled, its scrub
reading that monitor's count at the dragged moment.
Back unwinds in stages — expanded, panel, strip — and
collapsing lands the strip's identity on the widget the
panel came from: for Agents, the selected monitor's
widget stands as the strip's face. While a panel
stands, its widget's tap is Back; another widget's tap
switches panels. A panel's region under its head is
bounded and scrolls inside itself, so opening a panel
never takes the scene the page exists to show; the fit
holds in a panel's open state as in its shut one.

The **Workers monitor groups the standing workers by
kind** (the Author's term on #1351, 2026-12-19): a
class account under its head states the two classes
apart — the active count and the read-only count — and
its expanded form groups the workers themselves:
together (one list, the read-only class tagged on its
workers), apart (two headed groups), or one class
without the other, under a class switch naming the
classes it shows. The classes are the record's own
marking (#1453): a worker whose standing start carries
the marking is read-only; unmarked is active, never a
third state. The page's fold reads the marking from the
starts; the served record's worker record does not
carry it yet — that state-to-page leg is #1455's named
scope, and the grouping reads the record's field where
it stands, so #1455's landing completes the state
life's grouping with no page change. The expanded
Workers monitor also carries the **seat account** — per
pool, the working seats, the read-only seats named
apart (never inside the counted set, the staffing
derivation's own rule), the reserved seat standing as a
seat while the pool stands below its order, and the
order — read from the served record's staffing section
in the staffing record's own form, standing absent
where the record carries no section: the monitor shows
what the record states and invents nothing. The
section's supply leg stands filed as #1550.

The **Board panel restores the board views** the
re-founded page removed instead of relocating (the
Author's missing-75% term on #1351, 2026-12-19),
enumerated from the page's own history — the interim
page's sections before the #1207 rebuild: **Open
issues** (the journal's open issue items standing as
their own view, newest work movement first), **Recently
closed** (the retired Landed in the last hour under her
name for the view: terminal items whose last work
movement stands within the hour, capped at eight with
its more-line), **Waiting** (the retired section whole,
its historical derivation in the fold's own terms: an
item no worker holds whose standing is a wait or a
block, or whose latest movement is an issue's opening
or reopening, oldest first, capped at twelve with its
more-line), and **Latest** (the retired moves diary in
plain words, re-derived over the fold's items — every
item with a work movement, newest first, capped at ten,
each standing by its latest movement's plain line where
the record carries one; directions stand nowhere in
it, under the standing discipline). Working now is not
among them: it was never lost — it stands as the work
in hand, in the Work panel.

The board's **triggers view** (#1173, the Author's
direction of 2026-12-18: "The point of the signal page
is to see every signal as it happens so I can diagnose
issues visually") stands in the Triggers panel, last in
the panel family — the machinery's own state standing
after the movement it carries. **Every signal trigger
stands named, with its last tracked firing, its cadence,
and its state** — under the receipts rule (GR #1728) the
standing firing is the trigger's latest failure, the
tracked population; a trigger whose firings have all
succeeded stands with no firing on its row, its trace in
the journal's history. A firing, a silence, and a
failure are three different visible states, and a
trigger with no tracked firing yet reads as never
failed, not as absent. The view reads
the journal as it stands; it authors nothing. The
panel's region is bounded and scrolls inside itself:
the census stands seventeen rows tall, and opening the
panel never takes the scene the page exists to show;
the fit holds in the panel's open state as in its shut
one.

The triggers also stand **in the graph itself** (#1233,
the Author's form, 2026-12-18: "Like... More points in
the graph."): one point per censused trigger in the GPU
lane's own form, scattered through the graph's flow at
the place its function belongs (#1343, the Author's
correction of 2026-12-19: the triggers "should be
scattered throughout the rest of the graph where they
logically belong") — each repo's webhook in its own
desk's place, the assigner in the GameRight desk's, the
queue poller in the lane, the boards' round trip and
the staffing chains standing as chains off the root, the
Author's own point at the root alone — integrated into
the main area as points of the one scene, present
without opening the panel. No branch stands over them
and no vertical list of them stands anywhere. A
point's state is the view's own fold read in the
scene's language: firing filled in the working green,
latched filled in the triggers' hue, quiet a hollow
ring in the triggers' hue, stale a hollow amber ring,
refused and failed filled in the defect red, never
fired a hollow grey ring; its name stands beneath it,
and a tap opens its flyout with the card's facts. The
points stand at the workers' depth, their homes at
their own, as the lane's do. The panel's view stands
as the detail view; the graph's points are the same
triggers standing in the scene she opens to.

Each trigger's **routing** — where its firing actually
goes — stands on its census row and on the page (#1246,
from the routing census on #1233's face, read from the
system's live consumers, not its producers): a point's
label names its routing beside its state, and its card
and its flyout state the routing in plain words —
delivered to a named consumer, acted on where it fires,
journaled only, cannot fire, or still being built — so
a firing that reaches no consumer reads as one at a
glance, in the scene and in the panel alike. The facts
are the census's own, kept current the way the census
is; where a delivery is itself a build in flight (the
board-event router, #1172), the row states the standing
fact, not the finished one.

A trigger's failed firing is a journal event of type
`trigger.fired`, provenance `reported`, its ingress
server-stamped as standing: `refs` carry `trigger`
(the census key below), `outcome` — one of
**delivered** (fired and its work landed), **quiet**
(fired and found nothing to do), **latched** (fired and
a standing state held, so nothing new was emitted),
**refused** (the firing could not run or was refused),
**failed** (the firing ran and errored) — a short plain
`detail` where one adds anything, and `repo` on webhook
receipts only; the summary names the trigger's act and
outcome in plain words. The `source_key` is
`trigger:<key>:<epoch-ms>`, unique per firing, so the
journal's dedupe makes re-delivery harmless.

**The receipts rule** (GR #1728, the Author's word on
GR #1716's Question 5: "You don't track successful
events. You track the failed ones."): a receipt is
written only for the failed outcomes — **refused** and
**failed**, the actionable ones. A successful firing
(delivered, quiet, latched) writes no receipt: it has
already completed its action, and its trace is db
history — the journal's own record of the work it did.
The standing derivations follow the same rule: the
fold, the view, and the append-time projection carry a
trigger's latest *failed* firing as its standing
evidence, and a successful firing's receipt standing in
the journal from before the rule folds into none of
them. Write-before-deliver stands throughout: a failed
firing that cannot reach the endpoint stands in its
producer's outbox and lands with its true time. Cyclic
triggers' failures fire at the moment, off-cadence.

**Every trigger's fire condition names its scope**
(GR #1498, the Author's rule: triggers are scoped so
everything only fires under scoped circumstances), and
a trigger fires only when a circumstance inside its
scope matches. A firing that records an evaluation
rather than a matched circumstance is chatter by
construction — the firing is itself a journal event
every consumer folds and pays for, and for a
NOTIFY-driven consumer the record of an evaluation is
the next evaluation's wake. A cyclic trigger's scope
is its cycle, traced at the coarse cadence above; an
event-driven consumer's scope is its match, stated in
its census row. A trigger whose scope is genuinely
everything names that as its scope, with its reason.
Before this build, the wiring consumer and the
board-event router each recorded every pass that read
an event — the pair's firings stood at 96% of the
journal in the census on #1498's face, every one of
them an evaluation that had matched nothing — and an
idle house's journal read as anything but idle. Their
scopes stand in their census rows below.

The census — every named trigger in the chain, its
journal presence, and its gap, as denominated on
#1173's face:

- **The three repo webhooks** (key `webhook`, one row
  per repo: GameRight, DepthDriver, WhatDwellsBelow).
  A delivered delivery's payload events are its firing's
  presence. The gap was the invisible firing: a refused
  delivery vanished. The intake now journals a
  `trigger.fired` receipt for every refused delivery
  (signature or payload, latched per reason for an hour
  so a flood reads as one standing refusal) — the failed
  firing, tracked under the receipts rule (GR #1728). A
  delivery mapping to no event leaves no receipt: it
  fired and completed its action, and a successful
  firing is not tracked (GR #1173's quiet receipt, and
  GR #1514's latch that bounded it — 24,556 receipts in
  the 2026-12-20 window count, 92.8% of them check_run
  residue after GR #1479 — retire with the rule). A
  receipt is the intake's own firing, never a repo's
  payload evidence: the folds read a repo's last
  delivery only from events a delivery derived, so a
  refusal receipt stands on the webhook's row as a
  refused firing, never as a movement. The
  receiver is shipped package code, live at the
  deployment's next upgrade. Its
  routing is journaled only: a delivery reaches the
  journal and this page and no consumer, until the
  board-event router (#1172, in flight) carries it to
  the seat holding the work.
- **Queue poller** (key `queue-poller`): traces every
  five minutes, at the moment on a read failure and its
  recovery. Its routing is acted-on where it fires: its
  reads land in the journal at the firing, and the GPU
  facts it reads are also read directly by the
  smoke-fallback hook, which fires to HQ.
- **Runtime poller** (key `runtime-poller`): the same
  form over its five-second cycle. Its routing is
  delivered-to: the staffing evaluator's mirror consumes
  the lifecycle events it lands.
- **Script reader** (key `script-reader`): the same
  form over its three-second cycle. Its routing is
  delivered-to: the staffing evaluator's mirror consumes
  it, and the staffing evaluations are computed from
  its events.
- **Safety pass** (key `safety-pass`): a firing per
  cycle that withheld a line, from both relay points
  (the reader's screen summary, the activity publish),
  naming the count withheld.
  Its routing is acted-on where it fires: the
  withholding itself is the act, taken before the firing
  is recorded.
- **Activity poller** (key `activity-poller`): a firing
  per run — delivered or quiet at the run's end, refused
  or failed journaled through the outbox before the run
  exits. Its routing is journaled and displayed beyond
  its ingress act: this page reads it; the evaluator
  reads lifecycle, not activity.
- **Staffing runner** (key `staffing-runner`): a firing
  per five-minute cycle — latched when it fires,
  quiet when staffed, failed on defects. Its routing is
  delivered-to the inbox of record — the laptop
  deployment's inbox — and the staffing consumer
  (#1309, below) carries the journal's failure and
  divergence deliveries onward as wakes.
- **Staffing consumer** (key `staffing-consumer`): a
  firing per pass that reads the journal — delivered
  when a wake lands, quiet when the read wakes nothing,
  failed on defects. Its routing is acted-on where it
  fires: each wake publishes a `staffing.wake` journal
  event and an inbox signal line addressed to the
  owning desk in the pass, and per-desk hooks carry
  the wake from the journal to that desk's chat. Its
  feeds are the queue's job failures (`gpu.job_failed`)
  and the worker-set divergence flags (#1285's forms in
  the one `triage.flagged` family); the successor feed
  — a finished worker waking its desk with the declared
  successor — stages behind #1187.
- **Staffing listener** (key `staffing-listener`):
  denominated only — each NOTIFY wake emits the staffing
  firing under this key when the Postgres switch (#1180)
  lands; its wiring rides that act.
  Its routing is acted-on where it fires: the wake is
  the act — each notice drives the runner's cycle.
- **Emit route** (key `emit-route`): an accepted
  emission already stands as its own reported event;
  every refusal now journals a `trigger.fired`
  (refused) under the caller's name. Its routing is
  journaled and displayed only: a refusal's receipt
  reaches the journal, and this page is its only
  reader.
- **Board reconciler** (key `board-reconciler`): a
  firing per thirty-minute cycle — delivered when flags
  fired, quiet when none, refused on a board-read
  refusal. Its flags stand in this census as a named
  trigger source, beside the other triggers. Its
  routing is acted-on where it fires: the reconcile
  acts and the label/link flags land on the boards'
  faces; the grouping flags' delivery is the journal
  itself (issue #1368).
- **Figure reconciler** (key `figure-reconciler`): the
  pass writes no receipt for its own cycle (GR #1728):
  its findings stand as `reconcile.diverged` events and
  its failed reads as `gpu.queue_unreadable`, and the
  cycle itself — a successful firing, delivered or
  quiet — stands untracked. Its routing is the journal
  itself, and this page is their reader (issues
  #1539–#1542; the pass's own account stands at the end
  of this document).
- **Warden** (key `warden`): a firing at each relaunch
  of the reader, naming the exit it answers.
  Its routing is acted-on where it fires: the relaunch
  is the act.
- **Boot recovery** (key `boot-recovery`): a firing
  only when the ensure act restores a link or starts a
  unit, naming what it restored; a healthy ensure fires
  nothing — its act is the restoration.
  Its routing is acted-on where it fires: the
  restoration is the act.
- **Router timers** (key `router-timers`): a named row
  only — the timer engine stands built (#881) and run
  by nothing; #1204, the card that would have run it,
  stands closed not planned (its face carries why).
  Its routing is cannot-fire: no standing process runs
  the engine, so no firing reaches anyone.
- **Postgres notices** (key `postgres-notify`):
  denominated form only — under the Postgres backend
  every append is a notice; the switch (#1180) records
  its firings under this key when it lands. Its routing
  is delivered-to: the staffing listener consumes every
  notice as its wake.
- **Board-event router** (key `router-listen`): landed
  (#1172) — board events delivered to the seat holding
  the work, in the proven inbox form. Its firing is
  scoped (#1498): it fires when it routes — a delivery
  queued or verified, or a row disposition it names —
  and on a refusal or a failure; a pass whose events
  journaled only fires nothing. Its routing is
  delivered-to: the holder's inbox of record, and the
  chat wakes that ride it. A merge also carries the
  **landing wake** (#1503): the merged PR's predecessor
  issue's standing staging record — its successor
  declaration, or the landing record's successor line
  in that declaration's place — addresses a
  `board.landing_wake` delivery to the staged
  successor's holder, carrying the merge whole (the
  PR, its merged-at, the predecessor, the successor);
  a predecessor staging no successor is counted
  addressed-to-no-one in the router's status, so the
  silence is an addressing, not an absence. The
  recipient derivation itself stands in the store form
  (#1598): the holder join is a query over the journal's
  claim derivation (GR #1729) and a delivery is a row,
  derived by the shipped
  `boardroute` read — the registry had named this
  derivation since the rewire, and until this landing
  no shipped module carried it; the inbox form's
  consumer held the rule alone, in deployment code.
  The derivation carries the default in the store's
  own terms: a board event on an issue no worker
  holds is addressed to the owning desk, which holds
  its pool's unclaimed work, and the row reads as
  defaulted in its own refs
  (`routed: no-holder`, the join `no-holder-fallback`),
  never indistinguishable from a held delivery, which
  names its holder and its join. A derivation that
  yields an empty desk refuses by name and writes no
  row — an empty recipient is a defect in the pass,
  not a delivery. Two clauses of the table still await
  an ingress that journals them, as the router's own
  account has always stated: a priority raise and a
  blocked-by link derive no journal event, so no
  derivation routes them yet; the day an ingress
  journals them, the derivation's rows consume them.
- **Wiring consumer** (key `wiring-consumer`): landed
  (#1409) — main's carried due conditions, watched
  against the journal; when one lands, a `wiring.fired`
  event stands and a signal goes to main's seat. Its
  firing is scoped (#1498): it fires when a watched
  due condition fires, when its standing set is named
  or changes, and on a refusal or a failure; a pass
  that matched nothing fires nothing. Its routing is
  delivered-to: main's seat, through the inbox of
  record and the wiring-fired hook.

The deployment-side producers emit through a shared
helper beside them (the deployment's own `trigfire`
module, over the standing outbox and publish route);
the webhook receipts are the shipped package's own, in
the publish endpoint.

The board's **livestream mode** (#1082, the Author's ask:
off by default, hers alone; while on, the page
carries her direction as events, never raw chat text)
stands on a journal event of its own: the **direction
event**, `principal.directed`. The deployment's declared
principal — the Author — directs a desk or a worker at a
piece of work, and the event states who she directed
(a desk in `sub_contact`; a worker in `worker`, where the
direction was aimed at one), at what (the work's
reference in `refs`), and a summary of the direction in
the event's `line`. The summary is **authored by the
desk that received the direction, at the act of
receiving**, in the viewer line's own discipline — at
most 15 words of plain language — and it is never raw
chat text and never extracted from chat text by a model:
a direction no desk has stated in summary form is not in
the journal at all. The form is enforced in the envelope
at every door: a direction event naming no directed
party, carrying no work reference, or carrying no
authored summary is refused in plain words rather than
recorded half-stated. A desk records a direction through
the publish route (`gameright signal publish
principal.directed --desk ... --issue-ref ... --line
"..."`, to an endpoint or straight into a journal) or
through its deployment's emit form, whose directed act
the deployment's poller carries into the journal under
the desk's own name. One standing is named plainly: the
live deployment's readers run the published package, so
a direction record's journal carry rides the
deployment's package upgrade in the release flow
(#1139), the gate the phase and door carries ride — the
record itself stands in the deployment's emissions file
from the act of recording.

**Recording is not gated by the mode.** A direction is
recorded when it is received, whether or not any page is
watching: the journal is the house's record, and its
completeness does not depend on a viewing state. The
mode gates only the page's carrying, and **no control
on the page sets it**: no button, no parameter, no
switch, and no stored state — the mode's activation is
by the Author's route alone, in whatever form she
states when she states it, and until a viewing stands
under it the mode stands off in every viewing the page
serves. The denomination's history stands in three of
the Author's findings: #1168 (her finding of
2026-12-18: "And a visible livestream button...
Meaning other people can turn on livestream mode
instead of just me") took the public control off the
page whole, and its cure set the mode by the page's
own URL — the `livestream` query parameter; #1400 (her
ruling of 2026-12-19: "Did you make the livestream
mode enableable to anyone (instead of a local toggle)
again?") named that route a public switch in its turn
— a parameter anyone can append to a public URL is
enableable by anyone — and set the mode by a switch in
the page's settings surface, its state held in the
visitor's own browser storage; #1449 (her correction
of 2026-12-19: "Bro. I specifically told you twice not
to make that accessible through the page at all.")
named the switch the control's third form — a switch
on the public page is a control on the public page, in
whatever surface it stands — and the control stands
removed whole. The parameter now enables nothing: a
URL carrying it behaves exactly like a URL without it.
The storage key the switch's form read
(`signal-livestream`) is inert: nothing in the page
reads it, and a value a browser still holds under it
sets nothing. Nothing else turns the mode on — no
event, no default, no link, and no other surface does.
The mode is a viewing state, not a lock, and the
denomination claims no more for it: the journal and
its feed stand as they already stand, public as the
plan states. While the mode stands on, the page
carries direction events **live**: an event stands in
the moves only where its moment is at or after the
moment the mode was set in that viewing, so direction
recorded while the mode stood off is never
retro-shown — the mode is a livestream, not an
archive. A fresh direction
travels to its recipient on the tree as it arrives, the
way a worker's update travels to its worker. In the
moves a direction event stands in its own colour and
mark, its authored summary as its line, its meta naming
who was directed and at what. With the mode off the page
carries no direction events and shows no placeholder
for them: off means absent. Direction events are not
movement of any item — they fold into no item's state,
no desk, and no worker on the board; they stand beside
the movement, as the principal's word, or they do not
stand at all.

The app screen's text joins the board through the
**activity poller**: an agent-mediated poll of the
runtime's activity records — the store the Muse app's own
activity screen reads — on a denominated five-minute
cadence. The poller reads, for each worker standing in
the journal, the screen's newest action: its generated
title, and its thread's status title. The join key is the
journal's own worker id, exactly — the activity record's
agent id is that id, and no lineage mapping stands
between them. The carriage is one event, **`worker.screen`**,
published through the deployment's publish route under
the worker's desk: provenance `observed`; its summary is
the screen's newest action title, passed through the
relay screen under its cap (a title carrying a credential
shape relays as a stated withholding, never as itself
with holes); its refs carry the thread's status title and
the action's status; its source record carries the
action's and thread's own fields. The text is the
runtime's **generated presentation** of the work, stated
as such wherever it stands: it is not the worker's
authored line, and it is not the journal's own
`worker.activity` — the session reader's tool-call
supply, which stands untouched beside it. On the board
the screen text joins at the pop-up's text supply
(`popupTextFor`): where it stands **fresh** — its event
within fifteen minutes of the page's render clock, three
poll cycles — it takes the place of the fallback supplies
(the work label, the current activity, the movement's own
summary) and never the place of an authored line, the
movement's or the worker's, which is the worker's own
word for its movement. The worker's flyout carries it as
its own line, beside the authored line and the journal's
activity. Past its freshness window the text ages out
rather than standing as current: the pop-up falls back to
the standing supply, and the flyout's screen line stands
down. Delivery follows the pollers' discipline: a
durable outbox before delivery, per-desk tokens, state
advancing only after the outbox stands, delivery verified
by reading the journal back. The poll itself is an agent
act on a schedule, because the record's inspection
surface is agent-mediated — no script-shaped read route
stands, and the denomination claims none.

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

## The pr-verdict read (GR #1698)

The Author's ruling: "PR watchers shouldn't be polling
at all... That's not how a signal system works." The
verdict a seat used to poll GitHub for, per PR per
round, already stands in the journal — so the serve
composes it: `GET /pr-verdict?repo=OWNER/REPO&pr=N
[&issue=M]` answers one PR's verdict in `gameright
status pr-verify`'s standing output form, and the
command's serve form (`--serve`, see the status
manual) asks it, spending no GitHub API. The
composition (`prverdict/`) is a read of the journal
at request time, in the one projection's family: it
folds the PR's movements — the latest PR movement's
refs lifted into a PR payload, the latest settlement
standing on the current head lifted into a check-runs
payload — and judges them through the one judge
(`gameright.core.statusprjudge`), so the serve's
verdict cannot differ from the handed-read form's by
door. The landing half rides the same composition: a
merged movement dispatches to the judge's landing
verdict, and a named closing issue's state reads from
the journal's issue movements.

The read is bounded by the head's own establishment:
gathering scans backward from the journal's head and
stops at the movement that established the head under
judgement (or at the PR's opening), since no
settlement for that head can stand earlier. Two
states are the composition's own, because the journal
states them positively: a head with no settlement in
the record reads **unsettled** — the wait is the
verdict — and a PR the journal carries no movement
for reads **unknown**, never a silent green; the
unknown is the read's one unbounded case, since
saying nothing stands requires reading to the
journal's start. A movement derived before the refs
carried the verdict's facts reads as no record, never
as a fabricated one. The route is public like the
feed; a repo standing under the deployment's privacy
marks is refused whole, the verdict's lines being the
repo's content in derived form. Two remainders stand
named on the card's face, not built: the poll path's
`ci.green` carries the rollup word only and no run
set, so the composition does not read it; and a
same-verdict re-settlement on one head collapses to
the first recorded settlement under the journal's
dedupe discipline, as `ci.red`'s does — a re-run flip
lands, a same-colour re-run does not re-record.

## The typed store (GR #1565)

The chain's own traffic once stood dominated by its
evaluation churn: the journal was one undifferentiated
log, and every question a component asked of it was
answered by re-deriving state from the log — a staffing
evaluation that re-read the boards it had already read,
a router that re-parsed claim comments to know who held
an issue, a page whose two derivations could drift apart
on the same corpus. The re-derived form keeps the journal
as the movements record and stands the chain's **facts**
beside it in typed tables, in the journal's own database
(`gameright.signal.typedstore`): issues, deliveries,
evaluations, and the desk and component registries.
Claims stood among the tables until GR #1729: a claim is
not a board fact the boundary tables but a movement the
journal itself derives — the next section carries the
design — and the store's holder reads answer from that
derivation, in the same database.

Conversion happens **at the boundary**, in one registry
(`gameright.signal.convert`): every intake path — the
serve's webhook door, the adapter's poll — converts its
source records into envelope events through the registry,
and the boundary tables what it read in the same act, so
the store's board is complete by construction rather than
by a later pass. A webhook payload is a gateway to the
store, not an object of its own: the delivery's issue
object tables its row — and nothing else; its comment
folds no claim, because claim standing is the journal's
derivation, never a fold of board text.

The staffing evaluation derives from the store. Its board
is the typed issues table and the journal's claim
derivation read through the
sources' own shape, and its cycle makes **exactly zero
GitHub API calls** — every fact it reads already flowed
through the chain. A store whose board stands unseeded
refuses in plain words rather than reading an empty board
as no work. The evaluation's own health stands in the
store too: every cycle records its outcome in the
evaluations table — `ok`, `failed`, and `refused` for the
dead-letter case, whose dead count stands on the record —
so a dead evaluation is a row a reader can see, never a
silence, and the serve's `/health` answer carries the
last evaluations beside the journal's health.

Routing is a query over the claim derivation
(`router.route_query`): who holds an issue is one read
over the journal's derived standing claims, and the
router writes no standing of its own — its claim book is
its stall machinery, not a ledger — so the query and
every other reader read one derivation, the journal's.
Delivery is rows in the
deliveries table: a signal addressed to a desk stands as
a row until the serve's `/deliveries/ack` route marks it
delivered, and a desk's wake hook is one generic script
(`gameright signal wake-script`, generated from the
desk's registry entry) that asks the store for the desk's
undelivered rows and acknowledges them — no cursor, no
event-stream tail; the platform's own hook delivery is
the wake's carrier, and the row is its record. The drawn
set of desks and components derives from the store's
registries (`TypedStore.drawn_set`), never from an
enumeration taken by hand.

## Claiming at the trigger (GR #1729)

Claiming happens programmatically when a journal event
triggers work on an issue, managed entirely through the
journal's own store — there is no separate claims
ledger. The design stands in
`gameright.signal.claiming`, and the standing projection
carries it: a `worker.started` event naming an issue
effects that worker's claim on the issue **in the
append's own transaction**, and the worker's
`worker.finished`, `worker.departed` or `worker.died`
releases it. A take never displaces another worker's
live hold — the first live hold stands, and a colliding
take stands in the log as the attempt it was; a release
by a non-holder changes nothing. History's claim
events — the take and release kinds the retired gate
appended, and the forms the GitHub adapter derives from the
boards' claim comments and labels (a comment-form event
names its holder in its refs' author; the label form
names none, and its hold stands unnamed) — so a journal
primed from its whole log derives the claims its record
actually carries. The derivation is one, over the one
source: the projection's `standing_claims` rows, keyed
by repo and issue number in the journal's own repo form.

**Notifications.** A claim change is announced on the
journal store's own notification mechanism, per backend,
and the bounds are the backends' own:

- **PostgreSQL** (the flagship store — the one the design stands on; the house deployment's journal): the
  append issues `pg_notify` on the channel
  `gameright_claims` inside the append transaction — a
  change announces exactly when it commits, never
  before — and `PostgresJournal.subscribe_claims()` is
  the LISTEN side. This is SQL notifications in the
  full sense: any process connected to the store hears
  a claim the moment it stands or falls.
- **SQLite** (an afterthought backend, for small standalone deployments): the store
  offers no cross-process notification, and the design
  names that bound rather than papering it — the
  derivation is identical and in-transaction, listeners
  registered in the appending process
  (`SqliteJournal.add_claim_listener`) are called after
  the commit, and any other process reads the derived
  rows, which are never stale past an append's commit.
- **JSONL** (the interchange form): the file stands no
  projection, so `standing_claims()` folds the log on
  the ask — the derivation's rules, computed at read
  time; a typed store over a JSONL journal's sibling
  database answers no holders, the bound named in its
  code rather than filled from a second ledger.

**The composed read, re-homed.** The serve's `/claims`
route (GR #1691's composition, re-homed) answers the
derivation in one request: the standing claims whole,
with a span stating the seq the derivation stands
through and how many claims stand. There is no scan and
no window — GR #1691's window existed to bound a fold of
the log, and the derivation has nothing to bound — so
the core ledger's scan-bounded state retired with it:
no hold stands beyond the read's span, because the read
has no span to stand beyond. A repo standing under the
deployment's privacy marks contributes no claim rows.

**What retired.** The typed claims table (its fold of
comment grammar at the boundary, and its write-through
from the router) is gone; the router's claim book stands
as stall machinery alone. The claim gate's
assignment-form acts are retired — the hand claim and
release on an assignment-form board decline in plain
words — and the gate's journal-token leg retired with
the append it authenticated; the door Row derivation
served the act's journal event and retires as a claiming
gate with the acts. The comment-form claim acts stand:
they are board-side, and never had a journal leg. The
core ledger's assignment-form read stands re-homed on
the derivation: a derived hold stands on the derivation
alone (the assignment field corroborates; it does not
constitute), an assignment with no derived hold reads
unrecorded, and an assignment standing over claims all
lapsed is the fossil the sweep clears. The live
deployment's adoption of the derivation — its journals
re-priming onto the projection — is a later act, named
here and not performed by the build that lands this
design.

## The worktree assignment pool (GR #1731, #1958)

A seat's second need, beside its claim, is a tree to
work in. The pool keeps that need as a system: per
repo, a standing set of prepared worktrees under the
library bucket (`worktrees/<repo>/pool-<n>`), created,
synced, and reaped by the pool itself — not prepared
by each seat ad hoc, and not read off git's registry
live, where the router once read it (GR #1716's D6).
A prepared tree stands clean at `origin/main`,
verified: the reset is the pool's first discipline,
GR #1506's hazard being a standing checkout silently
diverged, and a tree whose reset cannot be verified
is quarantined — removed, its queue row spent — never
handed out on a hope.

The pool's state is the domain layer's
`worktree_queue`: a row stands `prepped` once its
preparation is done, `taken` while a Job holds it,
`spent` when it retires. The fill and the draw meet
on the queue. The fill (`gameright.signal.domainpool`)
prepares, releases, and cycles: a release is the reset
act — the seat's branch deleted, the tree cleaned and
back at `origin/main`, verified — retiring the taken
row and standing a fresh prepped row in its place; a
cycle reaps the takes whose Job stands finished by
the release act, then stands the pool back at its
configured size. Every movement the fill makes is
written through the write side's bridge
(`domainwrite.worktree_movement`), so the queue rows
are the record. The assignment itself is the draw's
act (the assignment act, above): a surface seats
itself — it takes its claim at the trigger (claiming,
above) and its tree from the pool in the same act; no
desk's hand places it. The seat makes its own branch
in the tree it is sent to, as a seat does in any tree;
no lease stands on a tree — a take's age is its row's
`taken_at`, and the claims system's expiry judges
holds, not trees. A take whose worker stands finished
but whose Job stands open is the reconciler's
stranded class: the reconciler spends the row, and
the cycle's prepare adopts the tree it leaves
standing. The acts stand as one command —
`gameright signal worktrees <prepare|release|cycle|list>`
— the list reading the queue and touching nothing.

The placement question GR #1731 left open — which
standing process drives the cycle — stands settled by
the deployment act on GR #1958's face: a runner among
the deployment's internal writers, under its
supervisor discipline beside the domain consumers,
running the cycle on its interval for each repo the
deployment serves. The pool's first form (GR #1731)
ran the same acts on the journal, with the assignment
as the pool's own journaled act under a lease; that
actor retired when the fill moved (GR #1958) — the
journal derivation stands in `worktreepool` as the
journal layer's own read of its historical pool
events, and the git substrate and the movement shape
both forms run on stand there with it.

## The GitHub access token (GR #1586)

The chain reads out to GitHub through one access, and the
access is a component of the deployment form in its own
right — `github-access-token`, kind `credential`, in the
typed store's component registry beside the store and the
serve, its machinery in `gameright.signal.ghaccess`.

**Placement.** The token is held on the journal's host, in
that host's own `gh` credential keeping. It is the
deployment's credential, not a seat's: it is never carried
in a repo, a chat, or a seat's environment, and no part of
the machinery ever reads its value — the standing read
names the account login, and that is the most it names.

**Scope.** The watched repos the deployment declares: read
and write on their boards, at the scope the owner's
provisioning grants. A repo outside that scope is not a
silent empty to the legs reading through the token; it is
a named state in the standing read.

**What reads through it.** Every live GitHub read in the
signal package derives its access through the component's
one runner (`ghaccess.run_gh`): the adapter's poll source,
the reconciler/census live source, the merge trigger's
live PR resolution, and the privacy derivation. The
deployment's own acts ride the same access: initial setup
and catch-up after shutdowns — the near-zero standard's
two named exceptions — and the hooks' direct-through-host
form when a server host is configured.

**Lifecycle.** Provisioning, rotation, and revocation are
the owner's stated acts on the host, each verified the
same way: the standing read re-run. **Failure face.** A
token absent, expired, or over-scoped is a named state,
announced by the machinery that needs it: a failed live
read whose own output names the access — the not-logged-in
markers, the bad-credentials markers — raises
`GitHubAccessRefused` naming the component and the state
in plain words, and the standing read
(`gameright signal gh-access`) classifies the host's
access from `gh auth status` plus one bounded read per
watched repo: `standing` (account named, watched repos
read back), `absent` (no gh, or no authentication
standing), `rejected` (GitHub refuses the read), or
`cannot-read` naming the repo (absent there, or scoped
under the watched set). Any other failure — a rate limit
is the standing specimen — is not the access's own state
and passes through as the error the callers already read.

The component derives nothing from the typed tables
(GR #1643's weighing, in its own terms): the tables are a
partial picture of the board, and the standing read
verifies the access against GitHub itself, never against
the store's picture — so the component's record and its
classification stand correct at any store coverage, and
claim nothing about what the store cannot see.

## The Resource Monitor: one resource queue system (GR #1726)

The third ingress of the design of record (GR #1721) is the
Resource Monitor: the configurable GameRight monitor for the
resources the signal chain tracks — in the Author's words,
"both the CPU and GPU queues should be the same general
design, so they should both be separate config entries in a
single resoure queue system in GameRight" ("resoure" as
transmitted). The system stands in `gameright.signal.resourcequeue`,
and it replaces the built state the series superseded: the
GPU queue journaled by an outside poller deriving its
lifecycle from its files after the fact, and the heavy-CPU
queue standing in a house system that wrote nothing to the
journal at all.

**One design, resources as entries.** A queue config (a JSON
document; the package ships the house's two entries in
`data/resource-queues.json`) declares each resource as an
entry: its name, its state directory, its cap (one by
default), its enforcement setting, the job classes it
accepts, and the journal its lifecycle is carried into.
The GPU resource and the heavy-CPU resource are two entries
of the one design; nothing in the engine knows either one's
name. The design itself is the two house queues' shared
shape, adopted: **submit / wait / status** over one JSON
record per job (the record is the cross-seat truth), job ids
of the form `YYYYMMDD-HHMMSS-slug-rand4`, a runner that
admits queued jobs under the cap while every job's execution
is a detached executor that writes its own record, and
wait's exit codes in the laptop queue's discipline (0
succeeded; the job's own code, or 1, on failure; 3 refused;
2 on a timed-out or unknown wait).

**Ready-to-run is the price of entry.** A submission carries
its whole payload — its command, its declared class, its
working directory — or the submit refuses it in plain words
naming the bad value or the missing piece; preparation is
not work that happens at the queue's head. Admission is by
explicit declaration only: a job names its class, the entry's
config names the classes it accepts, and whether each counts
against the cap stands in the config as data — the gate class
is the standing specimen, a class the config marks
non-counting, admitted the moment the runner sees it and
never waiting behind a capped tenant. Admission order is
priority, then submission order; at the default priority the
order is strict FIFO. Each entry's setting stands on its
status face in both positions: with enforcement off, a
submitted job is still recorded — its record stamps the
mode — and runs at once; an entry whose declared enforcement
is neither on nor off refuses submits, never silently
defaults.

**The carriage is the system's own.** A queue standing in
this system journals its lifecycle as it moves — `resource.job_queued`,
`resource.job_started`, `resource.job_finished`, `resource.job_failed`,
`resource.job_refused`, ingress `resource-monitor` — instead of
an outside poller deriving the same movements later. The
queue's records remain its operational truth (a queue is its
resource's guard, and a journal outage must never idle the
resource), so a carriage failure is stamped on the job's
record and named in the entry's status: visible, never
silent, never blocking. The monitor's read is the fold over
those events (`gameright.signal.resourcemonitor`, `gameright
signal queue-monitor`): each resource's tenant, its waiting,
its last terminal outcome and its last refusal, composed as
the prepared view a consumer pulls at start, naming the
basis it folded. The commands stand in the signal group:
`queue-resources`, `queue-submit`, `queue-status`, `queue-wait`,
`queue-run` (one runner pass; `--serve` keeps it standing),
and `queue-monitor`.

What this build does not do, named: the standing house
queues are not cut over — the laptop queue and the heavy-job
queue keep running their own machinery, and the GPU queue
adapter above remains the read path for the laptop queue's
movements until a cutover is commissioned as its own act.
The shipped entries declare no journal; a deployment's own
config names the journal its queues are carried into.

## The pieces

- **Adapters** translate each source's movement into envelope
  events: GitHub (webhook-first; polling is the reconciliation
  fallback only, and issue and review comments are in the
  subscribed set), the GPU queue (job lifecycle and the two
  tenant conditions — idle, and busy only with verification
  while productive work waits), worker runtimes, the gates
  registry, and the flag surface. The principal's comment is a
  first-class event type of its own. A check-run delivery
  derives the settlement's events (GR #1479, GR #1538,
  GR #1698): judged against the head's whole check set
  through the watcher's verdict core, every settlement
  enters the journal as its record, `ci.settled` — the
  fact itself, holder-free, its judged run set riding its
  refs — and the routing forms fire beside it: a settled
  red enters as `ci.red` and routes to the holding desk,
  and a settled green enters as `ci.wake` — addressed to
  the one seat the claims record names as holding an issue
  the PR references, and to no one else, so the seat
  waiting on that green is woken by the settlement itself
  instead of polling for it. The holder gate governs the
  wake's addressing, never the record: an unheld settled
  green records and wakes no one; red-so-far derives
  nothing. A PR movement's refs likewise carry the
  verdict's facts (head, state, merge instant,
  mergeability reading, draft hold) — the journal
  persists the envelope, never the source record, so
  the facts a journal-side composition reads ride the
  refs the derivation stamps.
- **The worker runtime** runs two deliberately redundant paths.
  Desks report through the shipped dispatch/finish wrapper
  (`gameright signal emit`), which appends one record per act
  to the deployment's emissions file; the runtime adapter's
  intake tails that file. The file carries two standing record
  shapes — the wrapper's nested record and the flat record a
  deployment's local emit form writes — and both derive
  through the adapter's one conversion point
  (`derive_emission`, #1577), the way a directed record
  derives through the shipped direction builder: whichever
  shape a record stands in, its movement keys identically
  and fires once. A record in neither shape is refused in
  plain words at the intake, and the carrying door announces
  the refusal where the record died — a dropped record is a
  visible state with its reason standing, never a silent
  skip a cursor passes over. The observed path cross-checks it
  against the runtime's own record through a live source —
  the session-file source reads the transcripts the runtime
  writes (one folder per agent under a configured root),
  joining parentage from the parents' own spawn records and
  finishes from their completion handoffs, with per-file
  cursors as the read's frontier. A worker the reported path
  missed still starts, finishes, or is named heartbeat-lost
  from the observed record; the same movement derived by both
  paths keys identically and fires once.
- **The Surface Monitor** (GR #1724) is the Surface
  Adapter's ingestion part, and it reverses the worker
  runtime's default: programmatic observation is the
  default wherever a system has access to its own session
  logs, and the reported path above stands as the fallback
  for a surface with no readable session store — kept,
  named as fallback, and never the default where a store
  stands readable. The Monitor stands on an ingestion
  driver's read (GR #1723: the driver makes the surface's
  records ingestible, whole and keyed) and derives what
  the records mean: a spawned session's `worker.started`
  and `worker.finished`, keyed exactly as the runtime
  adapter's observed derivation keys them, so a movement
  both paths derive fires once — the finish from the
  parent's completion handoff, the work label from the
  worker's own brief, the desk from its lineage root, and
  no death: a quiet worker reads running, and its death
  stays the runtime adapter's one heartbeat-missed
  derivation over the same records. It also derives
  `worker.activity` — the session reader's tool-call
  supply in product form: one event per tool call a
  worker's own transcript records, its summary the tool's
  name and a screened digest of its salient argument
  under the reader screen's discipline. That supply is
  the chat-history-to-readable piece in its first home
  (the Author's "It's both."): the Monitor's uniform
  logic turning what the driver reads into readable form.
  Its second home — an internal writer standing after the
  Monitor — stands staged under GR #1727. The Monitor's
  first poll is a silent baseline, as every adapter's is:
  movement is what changes after it. Two drivers stand
  beside each other under it: the Muse driver, over the
  session files the runtime writes on the Monitor's own
  machine, and the Grok Build driver (GR #1742,
  `gameright.signal.grokdriver`), over Grok Build's
  session store on its own machine — the layout the
  Author's Question 4 answer names, organized first by
  working directory and second by session id. The Grok
  driver reads the three records that state a session's
  movement and nothing else: `summary.json` states the
  session and its birth; `subagents/<child>/meta.json`,
  the surface's own spawn record, states the join (its
  brief riding the spawn call, so the label derivation
  reads it unchanged) and the finish (its header's fields
  alone — the child's report body is never read into a
  record); and `updates.jsonl` states the session's tool
  calls, for the activity supply. A child whose own
  session directory stands outside the store the driver
  is pointed at still has its birth stated, by its spawn
  record's start. The driver reads its store and never
  writes it; the deployment's route to the store is the
  deployment's act, as the Monitor's wiring is.
  **The Monitor's domain landing (GR #1957)** carries
  the derivation onto the domain layer, where the
  deployment now stands: the Monitor's sink is
  `gameright.signal.domainmonitor`'s domain sink — each
  derived movement lands as one row of the domain
  schema's `surface_observations`, in its own
  transaction, keyed by the movement's own source key
  so the same movement derived twice lands once — and
  the read layer composes each observed worker's
  standing observation (its last movement, its current
  act, its lifecycle state) as the prepared state's
  `surface_observations` member, the member the page's
  dynamic components read: a seat's status as an
  observation, not a stamp. A deployment runner stands
  the Monitor up over the Muse driver's store on its
  poll cadence, beside the domain consumers; the Grok
  driver's domain form is GR #1955's piece, riding the
  same sink. The realization half of the journal-era
  Adapter (surfacerealizer) has no domain form in this
  build: notices ride the domain layer's own relay and
  deliveries, and the module stands as the journal
  layer's, beside the drivers' journal forms.
- **The router** dedupes on each event's source identity, orders,
  live-resolves before acting, runs the timers (claim stalls,
  flag ageing, question deadlines, a green PR gone quiet), and
  applies the duplicate guard and the gate check before any
  dispatch. Its actuators are **notify-only**: they prepare the
  exact dispatch packet and signal the responsible seat; they do
  not fire.
- **The reconciler** replays the journal against the live
  sources, appends correction events for divergence, flags
  proof-less closures, and runs the **lost-waits census** as its
  standing measurement: open items whose wait is declared
  somewhere but not carried on the item's own face.
- **The measures** ship with the core: movement latency, lost
  waits, signal coverage, and coordination cost per landing —
  the instrumentation an efficiency benchmark reads, built in
  from the start rather than bolted on.
- **Derived signals** evaluate a condition read from the
  records on a caller's cadence — the pool-staffing signal
  fires when a pool's open worker set stands below its
  standing order while buildable work stands unstaffed.
  Its counted set excludes the read-only class (issue
  #1453): a worker whose started event carries the
  read-only standing stands in the fold — present, and
  named in the reading and the firing's evidence — and
  outside the count the order judges, per the Author's
  worker policy (2026-12-10). The standing's path to
  the page (issue #1455) is the one marking the whole
  way: stated on the started emission (`signal emit
  --readonly`), carried on the started event's refs by
  the runtime adapter, read by the staffing comparison
  from those refs, and carried through both folds —
  the SQL view's lifecycle walk and the event fold —
  onto the worker record the page renders from. On
  the page a read-only worker draws as a hollow
  triangle in its desk's colour — present in the
  scene, visibly not a counted seat — and its card
  and the legend name the standing in words. A worker
  the data does not mark draws as a write worker;
  there is no third state. Their
  episode arithmetic is one **sustained-condition primitive**:
  a condition stated with a hold fires once per episode,
  at the first read where the condition has stood continuously
  for the hold, carrying that read's evidence, and then
  latches until the condition clears. The primitive owns only
  the timing and latching; the watching stays the caller's,
  and a firing is a payload the caller answers — it actuates
  nothing.
- **The staffing runner** (issue #1164) is the pool-staffing
  signal's standing cadence in the house deployment: a
  supervised runner beside the deployment's other pollers, one
  evaluation every five minutes. It stands on the VM side of
  the deployment, because the board reads are native there —
  the evaluation reads the boards through the VM's
  authenticated `gh` — and the journal is reached through the
  deployment's own routes: the served read (`GET /tail`) for
  the fold, the publish route (`POST /events`) for a firing's
  append. Two consequences stand denominated: the runner keeps
  a mirror of the journal beside itself, appended from the
  served read under a durable cursor, and a firing's envelope
  ingress is the publishing agent the endpoint stamps from its
  token — the firing's staffing identity stands in its type,
  source key, and refs, as the module builds them. The pools
  record stands beside the runner in the command's `--pools`
  form, written from the principal's standing orders; a desk
  whose work gains no board staging in its own name carries no
  pool — the record refuses to guess, in the module's own
  discipline. The latch record stands beside the mirror. A
  firing's journal event appends through the publish route
  and its router signals append to the deployment's inbox of
  record over the deployment's file route, both written to
  the runner's durable outbox before either is delivered and
  each verified by reading it back; the onward carry from the
  inbox to the desks is the router's actuator layer, not the
  runner's. A cycle that cannot read its record, its journal,
  or a board refuses and names the defect in the runner's log
  and status file, and the latch advances only on a completed
  evaluation. The shipped command against a deployment
  directory remains the form for a deployment whose journal
  and boards stand local to it; the house runner takes the
  served form until the deployment's packages and the journal
  host's own board access stand in the local form's terms.
- **The board-state reconciler** (`signal board-reconcile`)
  maintains the boards' triage state itself, so it does not
  decay between audits: run on a cadence or woken on an
  issue-close event, it reads the open set's labels, faces, and
  native blocked-by links and computes two sets. The
  **reconcile set** is the mechanically certain case — a
  `blocked` label whose native blockers have all closed and
  whose face names no other bar — and under `--apply` the
  label is removed and the act recorded on the face. The
  **flag set** is the judgment residue: the label/link
  flags, posted on the face for the desk's cure — a
  `blocked` label with no link and no bar named, a spent
  link whose face's stated bar has moved on, and a filing
  carrying no triage state past a stated grace window (24
  hours by default) — and the grouping flags, which stand
  in the journal instead. The read also carries
  each issue's milestone and parent, and the flag set
  extends to the grouping axis (#1181), narrowed to the
  map's terms (#1230): an issue standing in a family — a
  sub-issue of an open umbrella, or an umbrella itself —
  carrying no milestone; a family or milestone member whose
  derivation record resolves to no door of the board's
  carried map where its body of work resolves doors; and a
  record naming a row or door the map does not declare.
  The flag set extends once more to the filing axis
  (#1413): the Acceptance birth check the filing form
  (protocol/filing.md) states — an open filing past the grace
  window whose body carries no `## Acceptance` head, or
  whose head stands empty, draws `filing-no-acceptance`,
  journal-carried on the grouping forms' precedent (#1368),
  clearing on the run that reads the head standing in the
  body. The axis reads two declared records beside the head
  (issues #1517, #1564): a filing's `Dependents:`
  declaration, whose declared dependent stands open with
  native blocked-by links — read on the run — that do not
  name the filing, draws `dependents-unwired`; and an audit
  finding's `Disposition:` record, absent past the grace
  window or naming none of its kinds (acted, deferred,
  dead), draws `finding-no-disposition` — both
  journal-carried on the same precedent, each clearing on
  the run that reads its record standing. The label vocabulary the axis first grouped by (the
  `task:` and `row:` families) is retired as evidence, and
  with it the `grouping-no-task` form. The umbrella itself
  stands exempt from the no-door form (it is the family);
  the grouping judgment
  shares the grace window, and the reconciler flags the
  bare family — it does not assign its grouping. Computing and applying
  are separate acts; without `--apply` the run only reports,
  and a posted flag is never re-posted while the state it was
  computed from stands unchanged. The grouping axis's flags
  are not posted at all (issue #1368): the journal is their
  channel — the next bullet's emission, latched per
  episode — and a cycle over a board carrying them posts
  nothing. A grouping flag a caller names as one that must
  reach a human posts once on its face, as the exception,
  and stands; the standing deployment names none. A run
  with no journal named states so, and its faces carry the
  grouping flags as before — no run silently drops a flag.
- **The reconciler's flags as journal events** (#1183): a
  flag raised on a face arrived nowhere as a signal, so
  triage decay stayed silent until the Author's eyeball
  found it. The grouping axis's flags now live in the
  journal outright (issue #1368): their face posts were
  the comment traffic audit's largest class — 838
  reconciler flag comments in 24 hours, 694 of them the
  one grouping kind, cycles re-posting what should stand
  once — and the journal was already their only real
  reader. Under `--apply` with a journal named, each flag
  an apply run raises is written into the signal
  journal as an event at the moment it is raised — type
  `triage.flagged`, the flag's kind, board, issue, and
  evidence carried whole — and routed to the board's owning
  desk and the orchestrator through the deployment's inbox
  of record, the interim form until the board-event router
  (#1172) succeeds it. A standing flag fires once per
  episode, latched silent until it clears and recurs — the
  staffing signal's latch discipline, through the
  sustained-condition primitive — under a latch record
  persisted beside the journal. Emission is an act of the
  apply run: a report run raises nothing anywhere. A board
  whose owning desk no record denominates still journals
  its flags and routes them to the orchestrator alone, and
  the run names the board as desk-unnamed; a desk is never
  guessed. The flags stand in the triggers view's census
  (#1173) as a named trigger source, beside the other
  firings — the grouping kinds among them (#1181, narrowed
  by #1230): a `grouping-no-milestone`, `grouping-no-door`,
  or `grouping-undeclared-door` firing is
  the census's record that a family stood bare on a board
  the reconciler reads, its evidence (the issue's milestone,
  parent, and door read as read) committed in the event's
  source hash. The house deployment's standing run is a VM-side
  runner in the staffing runner's form — board reads native
  through the VM's `gh`, firings appended through the
  deployment's publish route and delivered to the inbox of
  record over the SSH file route, written to a durable
  outbox before delivery and verified by read-back — on a
  thirty-minute cadence the latch keeps silent when nothing
  changes.
- **The unclosed-worker cures** (issue #1419): the census
  on that issue's face counted the finishes that land with
  no standing start and the finishes that never arrive.
  Both are journal-visible in the act now, and neither is
  left to the stale count. A `worker.finished` the publish
  intake accepts with no standing start under its key —
  judged against the journal's own lifecycle record, kept
  by the intake under the fold's matching — is flagged in
  the act: type `worker.orphan_finish`, provenance
  `derived`, its refs carrying the worker, the finish's
  item, the form (`mis-keyed`, where a start stands open
  under another key; `duplicate`, where the key's lifecycle
  already finished; `orphan`, where no start stands
  anywhere), and the finish's journal sequence. The finish
  itself stands as published; the flag is the visibility,
  not a refusal. And on the reconciler's cycle, an open
  desk worker's lifecycle whose item the board shows
  closed or merged receives its closing derivation: a
  derived `worker.finished` (provenance `derived`, ingress
  `reconciler`, `workerclose/`) keyed to the same item
  and worker, its source key the lifecycle's identity, so
  the fold closes the record by its own matching and a
  re-derivation dedupes in the journal. Job holders and
  ref-less lifecycles are never candidates: a holder's
  standing comes from queue jobs and stands as designed,
  and a ref-less lifecycle names no item the board can be
  asked about. The census's third class — a `gpu.job_queued`
  the queue never progressed — takes the same derivation
  judged by the live queue instead of the board: a queued
  job the queue shows terminal (its staged entry
  withdrawn, or the job itself in the queue's done) or
  absent from every queue section receives a derived
  `gpu.job_finished` on the same cycle, so its holder
  records dissolve and the channel's staged list carries
  only live entries. The terminal derivation stands over a
  visible aging because a withdrawn entry is the queue's
  positive showing that the job will never run — a
  terminal fact, not a silence. A dispatched staged entry
  is neither absent nor terminal (the queue handed the
  work to a job under another identity and records no
  link), so it derives nothing and stands named in the
  census until the queue's record turns or links it.
- **The flag stop** (issue #1693): a worker stopped in its
  act by an execution-risk flag used to be a silence — the
  seat stood frozen, no surface named it, and the schedule
  around the stop died unrecorded (the census on the
  issue's face: five specimens in a day, each found by a
  human asking). The stop is a state now, in the signal
  family's own vocabulary. The surface that sees the flag
  emits in the act, through the wrapper's two flag acts
  (`signal emit flag-stopped` / `flag-cleared`): the stop
  names the seat, the tree it stood in, the act the flag
  blocked, and the flag's species — `review-checkpoint`,
  clearable on the standing review, or `approval`, whose
  terms demand the Author's word. The record states the
  notice's existence and species, never its text or the
  flagged content: no field of the form can carry them,
  and the envelope refuses a stop outside the form
  (`worker.flag_stopped` / `worker.flag_cleared`, the
  form's refusal in `envelope/`). Both emission shapes
  derive through the adapter's one conversion point, on
  the finish's own terms: a flag record missing its
  moment or its fields is refused where it died, never
  derived half-formed and never skipped. The clearance is
  the stop's own closing event in the same vocabulary,
  stating its form — the Author's word, a re-seating, or
  the review's pass. On the one standing projection the
  stopped seat stands as a standing worker state: its
  record carries the stop (species, act, tree, moment),
  its item reads blocked, and the standing-worker count
  names it as what it is — not working, not vanished —
  under its own figure (`workersFlagStopped`) beside the
  running and stale figures; a stopped worker never ages
  stale, its silence being the named state rather than an
  absence. The state closes on the clearance, on the
  worker's finish or departure, or on a fresh start (the
  resumption a re-seating's start itself proves). On the
  page the stopped seat stands dimmed under its own mark,
  and its card names the stop in words. This build is the
  signal family's half — the vocabulary, the projection's
  handling, the page's state. The runtime-side trigger
  that calls the emit when a flag fires is house
  machinery under the orchestrator's supervision and does
  not wait on this build; the doctrine half (the clearance
  sentence as a required field of every brief, the
  approval species escalating in the act) is the
  orchestrator's, and neither half waits on the other
  silently.
- **The GPU lane's account** (`signal gpu-account`, issue
  #1330): the productive account of the GPU channel as a
  computed fold over the journal's `gpu.*` events, read
  over a stated window at a stated moment — who held the
  card and for how long, what completed, and the
  productive/background split under the standing
  definitions (productive is issue work; verification —
  smoke included — is background, always its own line,
  never summed into productive; unclassified is never
  silently productive). The card's account partitions the
  window: each second stands under one tenant or under
  idle, and productive time is named by issue. Waiting is
  the work axis beside it: a productive work's wait from
  its queueing to its start, split at the card's
  boundaries into behind a named tenant, chain-stalled,
  or card idle; a work queued before the window and still
  unstarted is named in a standing line, not accrued, the
  record being unable to date its departure. The queue's
  records are the fold's second source for what the
  journal does not carry: a job's lane (CPU-lane jobs are
  journaled through the shared done record's catch-up
  chain and stand under their own line, never the card's)
  and the runner's own result stamps, which govern a
  job's final run where they stand, every reconciliation
  counted in the account. What no source carries — a
  job's progress, its units completed and last output —
  the account names as a gap on every read rather than
  estimating across it: a standing tenancy is stated by
  duration and start evidence only. The account counts
  the lane's time by class; it prices nothing and grades
  nothing.
- **The review capture** (`signal capture-review`, issue
  #1238) photographs the page itself for review: one run
  takes the page's named views — the scene at its three
  depths, a worker's flyout, the panel standing, every
  census trigger's card, the panel expanded — at the
  Author's screen target (720x1600 device px), and files
  them as one set under the review folder, each capture
  stamped with the build it is of and a manifest naming
  what the set holds. A capture is a fully determined
  operation, so it stands as a command, not as a script
  a seat writes per occasion: the set discipline is the
  media group's build review set's (staged, swapped in
  whole only when complete), and the engine waits on the
  page's own standing signals rather than network idle —
  the settle the generic engine's budget timed out on.
  The published page is the default subject; a local
  tree's page can stand in its place, read against the
  same live feed.

## The Surface Adapter (GR #1723)

The new signal system's per-surface app (the design of
record, GR #1721), in the Author's naming: the app as a
whole is the **Surface Adapter**; its ingestion part is the
Surface Monitor; its outbound part — uniform NOTIFY events
converted into predictable agentic responses from the
configured surface — is the Surface Realizer. Her
distillation places the same step on both sides of the
journal: Surface Input -> Made ingestible -> Logged to
Journal; Journal Event -> Made ingestible -> Surface
Processes NOTIFY — and the made-ingestible step is the
swappable drivers.

`surfaceadapter` is that app: one process per surface, its
governing logics — the poll cycle's shape, the cursor's
keeping, the notify cycle's shape — identical on every
surface, and its per-surface difference carried entirely by
its drivers. An ingestion driver reads its surface's input
and makes each record an envelope event; a realization
driver makes a journal event into the surface's notice.
A new surface is added by writing its drivers and
registering their factory, never by forking the app.

The first driver set is Muse's (`musedriver`): its
sessions stand as folders under one root —
`agent-<agent_id>/sessions/<session_id>.jsonl` — and its
ingestion driver reads new transcript lines past a per-file
byte cursor, making each record ingestible as a
`surface.record` event keyed by the record's own identity,
so the same record read twice keys identically. What a
record means — the lifecycle the Monitor derives from
session data — is GR #1724's build on the ingestion
driver's shape; the response machinery that answers a
notice is GR #1725's build on the notice form. The second
driver set is Grok Build's (`grokdriver`, GR #1749): the
Monitor's Grok driver standing under the same interface,
its records made ingestible in the same form and its
factory registered beside Muse's, so the app polls the
Grok store as it polls Muse's sessions; it carries the
ingestion half only, no realization driver standing for
the surface yet. The process
form stands as `gameright signal adapter` (one cycle), and
the module's `main` with `--interval` stands as the
per-surface process.

## The Surface Realizer (GR #1725)

The Adapter's outbound half as a standing consumer:
notification consumption for a surface stands inside its
Adapter, with no central consumer tier between the journal
and the surface's processes. The built system's central
consumers — the board router, the reconciler, the wiring
consumer — stand against that containment, and each one's
disposition under this design stands recorded on GR
#1725's face: what they did by standing central programs,
the design answers with the journal's prepared views at a
consumer's start and NOTIFY through the Realizer as events
land.

`surfacerealizer` owns the consumption's governing logics,
uniform on every surface, the surface's difference riding
its realization driver. The **start pull** stands a fresh
Realizer's seq cursor at the journal's head — read as the
tail's one row, never the pool retrieved and filtered;
standing state is the prepared views' business, and a
surface's processes pull it at start through them — while
a kept cursor resumes after it, realizing what landed
while the Realizer stood down. The **consume cycle** reads
the journal's delta past the kept cursor (the read the
journal's own NOTIFY payload names: from the seq the
consumer holds), realizes each event through the surface's
driver by the Adapter's notify cycle, delivers each notice
as the surface's response, and advances the cursor over
exactly the ground the read returned. An event the driver
declines is consumed with its ground — the decline is the
driver's answer, not a re-read owed — and a row that
cannot be read as an event stands in the cycle's result as
a named dead letter, never silently skipped; the journal
keeps the row, and its tail and verify reads carry it
permanently. Where the journal pushes — the Postgres
store's `subscribe`, an append NOTIFYing as its
transaction commits — `follow` drives the consume cycle
from the appended-row notices themselves. Where it cannot
— the SQLite backend, which carries no cross-process push
— the standing process polls the consume cycle on its
interval: a delta read past a kept cursor, never a
whole-pool re-read, the backend's own stated corresponding
form; a pushless journal handed to `follow` is refused in
plain words with that form named.

The notice a cycle delivers carries the journal entry's
accompanying fields whole, in `SurfaceNotice.fields`: each
accompanying field the event carries — its authored
viewer line, its worker's label, GUIP phase and door —
with the entry's flags value (the flags enum a processing
check writes to accompany a text entry, GR #1730) lifted
out of refs to the fields' own name, where one rides. The
Adapter's notify cycle fills what a driver leaves unset
from the event itself, so the carriage is a property of
the machinery, not of each driver's care — and the
display-side wiring (the page's flourish effects on a
received-message NOTIFY, GR #1730's terrain) has something
whole to consume. The process form stands as the module's
`main`: one Realizer process per surface, its seq cursor
kept in a state file across cycles and restarts.

## The conventions

The signals run on four conventions carried on the issues
themselves, in key:value prose any reader can parse: **claim
records** (who holds the work, what movement is expected, by
when), **successor declarations** (what fires when this lands,
and on which trigger), **proof packets** (what proves the work,
and where the proof stands), and **decision packets** (the
question, the options, the recommendation, the default, the
deadline — a default applies and is recorded; a reserved packet
only escalates). Waits are carried on an item's face with the
standing labels — `blocked`, `needs-design-decision`,
`awaiting-verdict`, `waiting-external` — which is what makes the
census a measurement instead of an opinion. Beside the waits
stands the posture family — `audit`, the read-only
investigation worked by Audit workers drawing no seat, and
`blind`, the input-quarantined run whose face is output until
the run ends — commissioned-form work the chain's derivations
read as its own state, never as build work awaiting a seat;
their canonical spec stands in `conventions.POSTURE_LABELS`
and their board discipline in filing.md. Two more declared
records stand in the same grammar, read by the board-state
reconciler's filing axis: a filing's **dependents declaration**
(the work that depends on it, named by reference; the reconciler
flags a declared dependent whose native blocked-by links do not
name the filing — issue #1517) and an audit finding's
**disposition record** (what the finding became — acted,
deferred, or dead — whose absence the reconciler flags — issue
#1564).

The read-only investigation scenario's name in this system's
vocabulary is **Audit** (issue #1559; the Author's word,
2026-12-20): the audit seats are the read-only class whose
standing the staffing derivation carries, an audit's packet is
its findings' record, and no surface names the scenario
"Gather" — that word names GUIP's first stage, a build's own
collection on its way to Understand, and keeps that name
everywhere it names the stage.

## Setup is a shipped surface

Two generations stand on this surface. The signal system a
new setup stands up is the domain system, the current
generation: `gameright signal setup --domain-init` declares
the domain layer on the deployment's Postgres database (it
needs `--journal-backend postgres` and the DSN, and refuses
otherwise), the operator's `gameright signal populate
--deployment <deployment-dir>` performs the initialization,
and `signal serve` runs the domain serve ("The domain serve"
below). The setup account that follows — the printed steps,
the guided form, and
[signal-setup-guide.md](../protocol/signal-setup-guide.md) — is the
journal form, the prior generation, standing whole for the
deployments that have not cut over.

A deployment stands up from the package's own routes alone
(`gameright signal setup` with no arguments prints the steps):
the journal and one publish token (a hash at rest; the
serve stamps ingress from the token it accepted). Surfaces
share that bearer and name themselves with `--desk` and
`--worker`. The serve loads its token table at start, so a name
issued afterward is refused until the process loads the table again.
Webhook secret and declarations (timezone, flag receiver)
stand with them. `gameright signal setup --guided` makes
the guide's choices — one machine, the local surface, that
one token placed, the next steps in order — and
[signal-setup-guide.md](../protocol/signal-setup-guide.md) walks the
stand-up step by step to the deployment's own page — the
endpoint serves a small viewer at `/` rendering the chain
it serves, from its own state record. The printed steps also name the GitHub
access token in its own step, standing apart from the
lay-down: the deployment's credential component (GR #1586),
not a line inside a general configuration passage. The printed steps also stand the
worker-runtime path up from the same routes: the emit wrapper
for the desks' reports, and the adapter wiring (emissions file
in, session-file source as the cross-check, journal as sink) a
deployment drives on its own cadence. The same endpoint serves
the journal's live tail read, so a page fetches movement at
view time, seconds fresh, straight from the store the webhook
intake appends to.

## The reported-path-only ingress

One per-agent setup stands apart from the substrate the
rest of this document presumes. The reader derives starts,
finishes, and deaths from a runtime record it can read —
session files, a heartbeat. An outside agent on its own
machine has no such record the deployment can reach, and
before this mode stood declared, its missing finishes had
no agreed reading: a death was expected from a path that
cannot produce one.

The ingress declares the mode in its per-agent setup —
`deployment.json`'s `ingress_modes`, the agent's token
name keyed to its desk and its terms:

```json
"ingress_modes": {
  "grok": {"mode": "reported-only", "desk": "Grok",
           "declaration": "no readable substrate; reported path plus GitHub observed",
           "stall_after": 1800}
}
```

Under the declaration, the ingress's own reported events
are its record and GitHub's observed movement is the
second witness. The worker-set check honours the
declaration: a declared desk's standing workers are
excluded from the seat comparison (whose verdicts presume
a substrate) and judged on their reported path alone — a
worker standing open past its stall timer (1800 seconds
unless the declaration states its own) with no finish
reported fires `worker-reported-stall`, marked
**observed**, in the triage flags' standing form. No died
signal is expected from such an ingress, and none is
inferred, anywhere in the chain. An agent with no
declaration stands in the default substrate mode, and its
reads are exactly what they were before the mode existed.

## The figure reconciliation pass

The served record's figures are derivations, and a
derivation can drift from the thing it derives from. The
chain-derivation census of 2026-12-20 (issues #1539–#1542)
found the drift standing in four families at once — a
worker standing twice under two ids, job holders counted
over jobs the queue had already closed, a GPU tenant
standing as running ten hours after the queue closed it,
the journal node's count reading its window as its length
— reconciled against their primaries by nothing, so the
divergence was invisible until a census was commissioned
by hand. The cures and the standing watch:

- **Identity is canonical at ingest.** A worker is keyed
  by its runtime id. The publish intake binds a
  desk-emitted name to that id as an alias — by a binding
  the journal already carries, or by the same-item
  standing join (exactly one runtime-id worker at the
  desk standing on the event's item) — rewrites the
  emission under the id with the name carried in its
  refs (`worker_named`), and closes the name's own
  standing lifecycles in the act with a derived finish.
  A name never binds to another name, and never on an
  ambiguous join; an unprovable name stands as emitted.
- **Job holders read the channel's jobs map.** A job
  item confers holder standing only while the fold's (or
  the view's) own jobs map holds the job queued or
  running — never from the item's latest event alone, so
  a holder falls the act its job's terminal lands. A
  lifecycle standing on an item the board has closed (a
  merged or closed PR, a closed issue) confers no
  standing at all.
- **The tenant reads the queue's reads.** The fold and
  the view carry the latest queue read's standing
  (`gpu.queue_unreadable` / `gpu.queue_readable`, the
  record's `queueRead`): while an unreadable read stands
  latest, the channel serves no tenant and no staged
  set, and claims neither rest nor held — the tenant is
  unknown, not idle. A job the queue has no record of is
  closed by a derived `gpu.job_retracted`, never left
  standing as running.
- **The journal's count is the journal's length.** The
  record's journal leg carries `total` — the journal's
  own count at the record's head — and `window`, the
  window's count under its own name; the page's node
  reads both, labelled. (Sequences are not dense: the
  total is a count, never a maximum sequence.)
- **The stale figure follows the runtime's record.** A
  worker the runtime's events have pronounced dead
  (`worker.heartbeat_missed`, `worker.died`) ages out of
  the running figure at once; a worker the runtime still
  holds — its record seen in the window, no death
  derived — does not age out on silence. The two-hour
  silence remains the backstop for a worker the runtime
  has never spoken for.

Over those derivations stands the pass itself
(`gameright signal figcheck`, `figcheck/`): on the
deployment's own cycle it compares each served figure
against its primary derivation — the worker set against
the runtime's live seat record (the worker-set check's
comparison), the job holders and the GPU tenant against
the queue's own snapshot, the journal figure against the
journal's own count. A divergence appends a
`reconcile.diverged` event naming the figure, the
derived value, and the primary value, keyed by the
judged state's fingerprint, so a standing divergence
re-derived next cycle dedupes and a changed one fires
afresh. For the queue figures the pass also carries the
correction: a job the record holds open that the queue
holds terminal earns the queue adapter's own terminal
event (the adapter's source key, so the adapter's later
derivation dedupes to one), and a record-standing job no
queue record anywhere names earns its retraction once
its last journal movement stands an hour old. The pass
writes no receipt for its own cycle (GR #1728, the
receipts rule): a cycle is a successful firing whatever
it finds, and its findings stand in their own events. A
figure whose primary cannot be read is named, never
improvised around: a failed queue read marks its figures
unreadable for the cycle and retracts nothing, and an
unreadable runtime record leaves the worker figure
uncompared, stated in the run's report.

## The merge-event regeneration

A generated surface derives from the tree's sources, so
every merge into a watched branch can stale the surfaces
the branch carries — and until this leg landed, the cure
was a seat's: the next PR to touch a shared generated
file paid a manual merge-up and re-derivation by hand
(the specimen stands on issue #1591's face: two sibling
PRs re-derived the same baselines over the same main,
and the second landing stranded the first's branch).
The direction's fifth leg makes the merge itself the
trigger: programmatic signal events regenerate the
generative files whenever a PR merges into a configured
target branch.

The trigger (`gameright signal merge-regen`,
`mergeregen.py`) is a chain consumer in the one-shot
form the figure reconciliation pass set: a run reads the
journal forward from its cursor for `pr.merged` events
on the configured repos, and each merge resolves live
before any act — the PR's own record names its base
branch and its merge commit, and the fire judges those,
never the event's summary prose. The targets stand in a
record the deployment declares (`regen_targets`, or a
`--targets` file): per repo, the branches whose merges
fire, the managed checkout the act renders in, the
remote, and the render identity where the record
declares one. A merge into a branch the target does not
configure is named in the run's report and earns no
event — it is not this trigger's fire.

The act is the standing render act itself —
gameright-core's `generate_all_run`, the remake half of
`gameright setup generate` — reached, not duplicated.
The trigger positions its managed checkout (its own
tree, never a seat's) at the target branch's current
head, the merged tree as it stands with the merge
commit inside it, and runs the remake with no pull: the
positioning is the pull. What the renders changed is
committed to the branch and pushed, under a declared
render identity — the target's record names it, or the
checkout's own git configuration carries it; where
neither stands the act refuses in plain words rather
than authoring a commit under a name nobody declared.
The freeze is the merge (the design record for the
flow, `design/freeze-pull-generate.md`); the record
there named a push-fired workflow as the trigger, and
the journal form supersedes it on the direction's word,
with a safety the push form had to buy with path
exclusions: a render commit is a push but not a merge,
so a trigger keyed on the merge event cannot loop on
its own output.

Every fire earns exactly one outcome event in the
journal, keyed `regen:<repo>:pr:<n>`: `regen.rendered`
(the act regenerated and committed; the render commit,
the positioned head, and the remade surfaces stand in
its record), `regen.current` (the read fired and the
merged tree already stood current — the stand-down as
its own journal fact, not an absence), or
`regen.failed` (the live read unreadable, the PR
standing unmerged under its own merge event, the
checkout dirty or unpositionable, no identity declared,
the render refused, the commit or push refused — the
failure's plain words stand in the event). A failed
fire lags the surfaces, never breaks the sources: the
merged tree stands regardless, the failure stands in
the journal where it is seen, and the next merge's fire
re-derives the whole tree, with the hand cure
(`gameright setup generate` in the checkout) beside it.
Idempotence is derived, not remembered: an outcome
stands in the journal under its fire's key, and a run
that re-reads a merge — its cursor written after the
outcome, or lost — finds the outcome in its own window
and stands the fire down; the cursor is a reading
bound, never the record of what fired. The run writes
no receipt for itself (GR #1728, the receipts rule):
the fires' outcomes stand in their own events, and the
run that carried them is a successful firing, which
stands untracked.

What the trigger does not carry: the deployment's
standing cycle that calls it, the live targets record's
contents, and the render identity's push standing under
branch protection are the deployment act, named in the
landing record on issue #1591 — the build lands the
trigger and its record; the wiring is a separate,
stated act, as the figure pass's adoption was.

## The write side (GR #1765)

The domain schema's tables stand written by the three
ingress points and by nothing else (`domainwrite/`).
A write is an ordinary INSERT or UPDATE on the table's
natural key; there is no generic event row behind it.
Each signal lands in its own transaction, and the
writes fire `NOTIFY` at commit — on the
`gameright_domain` channel with a payload that is a key,
never the record (`{"table", "id", "key"}`), and claim
movements on the standing `gameright_claims` channel in
its payload's form — so a consumer wakes on the notice
and reads the row; the notice is never the record.
Idempotency is the natural-key constraint's: a
redelivered signal updates in place or no-ops, and no
path double-records.

The GitHub ingress writes issues and pull_requests from
their deliveries — the checks onto the PR row's jsonb,
merged per run name — and the relations from the
relation events: `issue_dependencies` writes and clears
`blocked_by`, `sub_issues` writes and clears
`parent_id`, each delivery carrying both issue ids, so
no outbound query stands anywhere on the relations'
path. Claims arrive as the same signals the journal
derives from — one derivation judges both layers — and
land as the claim columns' one conditional update: a
take never displaces a live hold, a release acts only
for the holder. A label transition names no holder, so
it writes no claim: the label lands, the claim columns
stand, and a holder slot that cannot state an unnamed
hold is the stated bound — label-board claims arrive
through the assignment act.

The per-surface ingress lands the Monitor's and
Adapter's derivations as writes: a worker's start opens
its row (the parent joined by name where the event
names one, else derived from its own `sub_contact` —
the fold's derivation, carried into the writer by
GR #1817, joining the desk's standing row and minting
none, at the start and at the close — the level by
the row's trigger) and its Job where the event names
a tracked issue; a finish, departure, or death closes
both; a flag stop writes its episode and a clearance
stamps it. The Resource Monitor's ingress writes the
two queues: the resource carriage's transitions progress
one standing row through the queue's states (a refusal
is its own row, carrying its reason; a transition with
no standing row writes nothing and fabricates nothing),
and the pool's movements prepare, take, and retire
worktree entries — an entry stands in the queue only
once its preparation is done, and a take links the
worker's open Job.

What this build does not carry: the assignment act
itself (GR #1766 — the writers write claim columns only
as signals carry them, and no claim statement stands
here), the read layer's views beyond what the writers
need (GR #1767), the live deployment's subscription
widening that delivers the relation events (GR #1769 —
the shipped handler is this build's), and raw intake:
no writer stores a signal's raw payload, the draft's
first open question standing open.

## Corpus population at initialization (GR #1772)

The domain tables stand populated at a signal server's
initialization by the one act the GitHub boundary law
reserves for bulk questions: the corpus pull
(`domaininit.py`). One pass over two paginated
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
operator's explicit act — with `--full` beside it as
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
## Consumption: wake-and-reread (GR #1768)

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
`domainassign.py`). One source of truth, per her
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

What this build does not carry: the live deployment's
cutover (GR #1769 — no live consumer is swapped and no
live database is touched here; standing the
deployment's processes over onto these forms is the
cutover's act), and GR #1730's ingress route, which
stages from this build and the write side.

## The shadow discipline and the assignment record (GR #1187)

Programmatic assignment's shadow half, re-grounded on
the domain layer (slice S1 under GR #1925; the design
record stands on GR #1187's face). The loop the refill
consumer carries stands live in the grouping form
above; what the shadow adds is the discipline for
proving a draw behaviour before it goes live, and the
record the proof stands on. At every finish the refill
consumer answers, where a waiting seat stands for the
draw, it first computes the standing experiment's
would-be seating — the draw's own in-transaction acts
over the staged read, under a savepoint the cycle
always rolls back (`domainshadow.py`). The guarantee
is the rollback's, not a promise beside it: no claim
pair stamped, no worktree or gate entry taken, no Job
opened, no grouping consumed, and no delivery a desk
could mistake for an outcome — the computation's only
standing write is its row in `assignment_shadow`, the
schema's shadow record: the occasioning finish, the
experiment's name, the would-be seating (the grouping,
its members, their trees, the gate) or the leg it
stood on in the act's own vocabulary, with the member
the leg names. The consumer's own judgments —
readiness, the reserve — stand outside the acts and
are not re-judged; where they hold the real seating
back, the record shows the shadow's pick against the
outcome's own words, a divergence whose cause the
record names.

The grading is the row's second half: the pick read
against the next seating that stands for the desk —
the refill's own outcome in the computation's cycle,
or a seating standing open in `work_records` — the
first resolution standing, under the design's
divergence classes: `agreement`; `chose-differently`
(both picks named); `shadow-unfilled` (the shadow
assigned, the actual filled nothing in its cycle);
`actual-over-leg` (the actual assigned, the shadow
stood on a leg — the data's gap, the leg named); and
`stale-face` (a member of the pick claimed in the
interval by a seating other than the one graded
against). One experiment stands at a time, named in
the record itself; the first is the standing draw as
its own control, proving the record home, the rollback
guarantee, and the grading against the loop's own
seatings before any new behaviour is shadowed. The
chain reading (GR #1927) is the second experiment, and
runs on this machinery in its own slice.

The record's read surface is `signal
assignment-record` (its MCP op with it, read-class —
GR #1191's gap 3, no exception entry): the refill
outcomes and the shadow record composed together, the
read the flip's evidence stands on. The flip itself
is a later, named act under the Author's corrected
gate terms as the design record states them — a clean
pass goes live in the act with a status line; only
unreliability reaches her as a decision.

## The house order (GR #1558)

A house order stands in the chain as a record, not a
second system: an issue triage authors on the board,
carrying the `house-order` label, whose terms ride as
labels on the same record — `pool:<label>` (a
grouping stands in the order's pool when its umbrella
or any member carries a named label), `scope:<desk>`
(no scope label standing means the order scopes the
house), `except:<token>` (a desk of that name, or
work carrying that label, stands outside the order's
reach), and `lift:<label>` (the order reads lifted
when no open issue carries the named label; its own
closing is the Author's-word lift and reads the same
way). A `Mechanics:` field line in its body names its
mechanic — `finish-current`, the specimen's, standing
as the default the record reads when the line is
absent or names no known mechanic; the layer seats
only at finishes and holds no recall act, so the two
mechanics bind new seatings identically, and the
field stands as the record's term, read and carried.
The layer derives the order's standing form one-way
from that record (`standing_orders` in the read
layer; `domainorder.py` at draw time) — the board
remains the one source of truth, no order is authored
in the layer, and an order naming no pool binds
nothing: its incompleteness stands visible in the
read surface, never as a silent halt.

The refill consumer reads the standing order that
scopes the freed seat's desk at draw time and judges
the draw's pick beside readiness and the reserve: a
pick the order excludes stands unfilled as
`seat.unfilled` with the reason `order` — the
delivery naming the order, the pool it constrains
seating to, and the account of the exclusion (no pool
label standing on the grouping's umbrella or any
member). The order is the seating's named remainder,
never a vanished one, and nothing is taken past it:
no claim, no tree, no Job. The judgment is the
consumer's own, not a draw behaviour — the draw and
the shadow computation stand untouched by it, and the
shadow grades the cycle against the outcome's own
words, which name the order.

Nonconformance is the reconciler's noticing, in its
standing form: the `order-nonconformance` branch of
`standing_conditions` — a Job standing open, opened
inside a standing order's window (its record's
landing), naming work outside its pool: the work's
issue and its umbrella carrying no pool label and no
exception's label, the desk in the order's scope and
not excepted. A finished Job stands no row; the
condition is a derivation over the standing state,
noticed by reading, and corrects nothing itself.

## The reconciler noticing and the launcher (GR #1822)

The reconciler exists so divergences no signal
announces still get corrected; the noticing exists so
its existence is itself standing state, readable
without reading its code. It stands in the read
layer, in two members of the prepared document.

The first is the **conditions**: the divergences the
reconciler watches for, stated as standing state —
one row per standing instance in the
`standing_conditions` view, carried in the document's
`conditions` member and its own panel. Each row names
the condition in the audit's plain words, the table
and row the instance stands on, the row's natural
key, its ground in plain words, and the moment the
ground dates from. The four classes are the
reconciler's own — stale-claim, orphaned-job,
stranded-worktree, stranded-resource — and the house
order's branch stands beside them
(`order-nonconformance`, GR #1558: work standing
open outside a standing order's pool); each reads
its holder's or worker's standing whole: finished in
the tables, died under the launcher, or open with no
sign of life. That third form is the build's reason:
the corrected audit on the card proved divergences of
these classes whose holder or worker never lands in
the tables as finished at all, so the branch's
narrower query cannot see them — "never happened" has
nothing to do with "can be detected." The condition
stands readable either way; the ground states which
form the instance presents.

The second member is the **corrections**: the
reconciler's own acts, persisted in the
`reconciler_corrections` table in the pass's own
transaction — kind, table, row, ground, and the
moment — and carried in the document's `corrections`
member, newest first. A correction that stands
unrecorded cannot happen; a clean pass adds nothing.
The census carries the noticing as counts by class
beside the corrections' total. The page's work panel
renders both members in the standing-record grammar —
the conditions named with their grounds, the
corrections as counts by class with their recent
grounds — never a firing count.

The standing-conditions slice (GR #1945–#1948,
GR #1951) extends both halves. The conditions view
gains four branches in the same form. A heavy-cpu
queue entry standing started past its class's bound
is `heavy-job-overrun` (GR #1945): the bounds are the
classes' own — thirty minutes for a suite, a release
check, or a fingerprint run, sixty for a media
render, ten for a gate — and the ground states the
elapsed run against the bound, so a heavy job's age
is the system's fact, not a discovery someone makes
by hand. The composed census standing unrefreshed
past its bound (five minutes) behind the domain's
newest movement is `census-disagreement` (GR #1946);
its count form — the composed workers panel against
the standing set it prepares — is evaluated by the
reconciler's pass, since the view stands before the
prepared panels in the read layer's standing order.
A seat quiet past the family's bound whose row states
no ground — its quiet deriving as the local-course
remainder, the ground that states no wait — is
`quiet-seat-residue` (GR #1947, narrowed by the
finish-path ruling to the residue alone: a row open
past an end the machinery missed, GR #1950 its ground
truth). And a seat whose end stands observed in the
surface member while its row stands open is
`unclosed-end` (GR #1951) — which the pass does not
merely notice but closes, as the fifth correction:
the worker's standing set finished, its open Job
closed as finished at the observed end, its claims
released, all in the pass's transaction with the
observed end as the correction's ground. No desk hand
and no seat act stands in the finish path; the desk's
hand-appends of 2026-12-24 stand as the last of their
kind.

The firing classes — overrun, disagreement, residue —
are carried by the pass to main through the wake
fabric: one `standing-condition` wake row per
standing instance, keyed by the condition, its
subject, and the instance's identity (the moment the
ground dates from; for the census freshness form, the
stale composition's generation, so movements landing
behind a dead refresher do not fire per movement),
its NOTIFY fired inside the pass's transaction and
delivered at its commit. A condition that stands
across many passes fires once; one that clears and
stands again fires again. The default is silence:
agreement, grounded quiet, and jobs inside their
bounds are non-events no one reads. GR #1948's
generated-class condition stands retired by GR
#1929's landing — the automated course carries
merge-up, regeneration, and bank unattended now, so
the class is the course's to cure or escalate — and
no branch for it stands in the view; the retirement
is recorded on its card.

"No sign of life" is the read layer's aged standing,
stated on the worker's own row: a worker's last
movement is the newest trace it leaves anywhere in
the record — its row's current version, its Jobs'
starts and finishes, its claims, its flag stops — and
the head is the record's own latest movement, never
the wall clock, so the prepared state changes only
when the record changes. A worker stands aged when it
stands open, is no desk or Orchestrator root (the
assignments table names the roots; a root's silence
is its standing), stands under no open flag stop (a
stopped worker never ages — the stop explains the
silence), and its last movement stands more than the
stale age — 7,200 seconds, the fold's own weighing
(GR #1365) — behind the head. A movement landing on
the worker un-ages it at the next refresh.

The launcher is the noticing's second half, and its
split is the card's: the house's own processes can be
wrapped, the runtime's own seat-spawning cannot, from
inside. For the wrapped half, `domainlaunch.py`'s
`DomainLauncher` holds a worker's identity and runs
its process in the foreground: the worker's row
stands opened in the write side's started form before
the call (a row already standing open is adopted, not
re-opened), and the ending is written through the
write side's `worker_exit` in the act — a clean exit
writes **finished**; any other exit writes a new
standing, **died**, with the exit state standing on
the row (the code, the signal by name, or that the
process could not be started), the pair held by a
check on the row: the exit state stands exactly on
died rows. The Job closes in the same act — finished,
or died with the exit state as its proof — the claims
clear as at any close, and the NOTIFY fires in the
act, so the desk learns of the death from the
record's own signal. The condition stands in the
noticing named **died-unexpectedly**, its ground
carrying the exit state. Its consumer is the revival
rule: the desk attempts the revival into the stopped
seat's own conversation while the seat still stands.

For the runtime's seats, the bounded form stands as
the card states it: the same condition, noticed by
reading — a worker row standing open with no sign of
life, its ground stating that it is noticed by
reading. The two forms are not smoothed into one:
what the house wrapped, the record knows in the act;
what it cannot wrap, the record states as a read.

The bounded form gained its prevention in GR #1882.
The runtime's own records state a seat's end — the
completion handoff the runtime writes into the
parent's transcript at the seat's finish, and the
seat's own transcript silence past the declared
heartbeat interval for its death — and the runtime
adapter has always derived both. The runtime intake
(`domainruntime.py`) lands those derivations on the
domain layer: the finish through the write side's
event writer, the death through the launcher's own
terminal write (`worker_exit`), its exit state
naming the standing open flag stop's species where
one stands — a stopped worker never ages in the
noticing, the stop explaining its silence, so the
flag-stopped seat's ending is this write's to land —
and otherwise the silence itself, with the last sign
of life it stood at. Two guards read the domain row
first: a row already standing terminal takes no
second write, and a seat parked on the relay (GR
#1821) is landed nothing — its silence is the park,
not an ending. The noticing stands unchanged behind
the cure, the guard for whatever the runtime's
records themselves cannot state; the census form
re-run reads the silent-end class contributing no
rows the mechanism's own course leaves behind.

Adoption rides the standing deployment update, as
every domain build's does: the deployment's runners
construct the launcher as they construct the
consumers, and the read layer's new panels and
columns stand on the live deployment when its read
layer is re-stood. This build made no live write.

## The current set (GR #1843)

The Author's direction — make sure the system is
properly clearing finished workers from the signal
page and the database — found the composed current
state carrying every worker row the tables held:
at the finding's read, 1,131 rows of which 1,095
stood finished, in a 2.1 MB document. The finishes
were written and labelled correctly; they simply
never dissolved out of the composition.

The cure is a composition act in the read layer.
The composed document's `workers` member and the
workers panel now prepare `standing_current_workers`
— the standing workers whose standing is not
finished — so the current set is the open set: the
open, the parked (an open worker standing under a
relay flag), and the died, who stand beside the open
until their own disposition, because the death is
its own standing and its consumers (the noticing,
the revival rule) read it where it stands. A
finished worker dissolves at its finish's refresh,
and nothing is deleted: the record stands whole in
the workers table, its versions in the history
twin.

`standing_workers` itself stands unfiltered beneath
the current set, as the by-id composition. Its
readers name finished rows for standing facts, not
for the current set: the consumers' holder join (a
stale claim's holder is finished by definition), the
merged-PR routing (a PR's worker, ordinarily
finished by merge time), the `/claims` composition,
and the relay desk's membership read. Filtering the
view would have silently rerouted or blanked each
of them; the dissolve stands at the composition
points instead. What the page's fold needs of a
finished holder — its desk, for a claimed item whose
holder no longer stands in the scene — the issue's
own member carries: `standing_issues` states
`claimed_by_desk_name` beside `claimed_by_name`,
read off the same by-id composition, and the fold
falls back to it. The census is untouched: it counts
the tables whole (total, open, finished, died), as a
census should.

Adoption rides the standing deployment update: the
workers panel's source change and the issues view's
new column stand in the read layer's restated panels,
rebuilt when the deployment's read layer is
re-stood, and the first post-adoption `/state` read
stands on the card in the finding's own terms. This
build made no live write.

## The domain serve (GR #1769, GR #1813)

A deployment declaring `domain_init` serves on the
domain layer through its own composition —
`serve_domain` in publish.py, with its own handler.
The webhook intake writes through the write side; the
token publications route to the domain writers by
type, every unmapped type named in the answer; `/state`
answers the read layer's prepared document;
`/pr-verdict` composes from the read layer; `/claims`
and the deliveries routes compose from the domain
tables; `/health` answers the domain layer's standing
alone; and the journal-bound reads (`/feed`, `/tail`)
answer with the retirement named, as a signpost, not
a store. The presentation refresher stands in the
serve's process, woken by the read layer's own change
notices.

No journal stands in this composition (GR #1813). The
first form (GR #1769's landing) opened the journal
beside the domain layer in one process, and the
cutover's switch found the two layers claiming the
same names in one schema — the journal's open
re-standing its projection over the read layer's
views. The defect's statement is the Author's: the
old system was still in place. The journal leg carried
nothing the domain serve needs — every route already
branched to the domain layer, the watch and alias
books fed an append path the mode never took, the
pumps restated a retired store, and `/health` vouched
live for that store's standing — so the cure is a
scrub, not a truce: the domain serve opens no journal,
stands no projection, and contains no path that can
stand the old system up. The journal serve stands
whole as its own composition and its own process —
the old system's remaining home, in the deployments
that have not cut over, unchanged by this build. The
command surface dispatches on the deployment's
declaration to one composition or the other; each
process stands one form.

## The relay (GR #1821)

A worker that hits something it cannot understand to
continue does not despawn: it asks. The relay stands
in `domainrelay.py` on the domain layer's machinery —
`relay_entries`, one row per exchange, and the asking
worker's flag, `workers.direction_relay_id`, null at
rest. The parked state derives from the flag standing
non-null, in the claims idiom, and the read layer
names it `direction_requested`: the workers panel
carries the flag and the derived state, the relay
panel carries the exchanges, and a parked worker
stands in the prepared document for exactly as long
as its wait stands.

The ask is one call — `gameright signal relay-ask` —
and one transaction: the entry written, the flag set,
the notice fired at commit on the relay's own channel
(`gameright_relay`, the entry as its key, never the
record). The call then LISTENs and hangs — no polling
anywhere in the path — until the answer's write wakes
it; it re-reads its entry, prints the answer to its
own output as its return (from the worker's side, the
call simply answers, like any call that took a while),
and clears its flag in the act of resuming. The desk
side is `gameright signal relay-answer`: the answer,
its answerer, and its moment written to the entry's
own row. The authority is enforced by the answering
worker's row — the entry's target, its target's desk
root, and main; anyone else's answer is refused in
plain words. A desk closing an entry by hand
(`--close`) is the same write with the closing words
as the answer. No outer bound stands in the
machinery: a wait ends by an answer or a close. The
desks' notice of a standing ask rides the consumers'
standing form — `RelayDesk`, a wake-and-reread
consumer on the relay channel, reading the open
entries standing for its desk through the read
layer's views.

The wait is re-enterable, because the state lives in
the row, not in the call. A call cut by the tool
surface's timeout re-fires the ask against the same
entry (`--relay-id`, or the standing flag itself —
the ask is idempotent by both) and an answer that
landed meanwhile returns immediately. A restart
leaves the parked state standing in the prepared
document with the entry whole for its re-attach.
Both are rehearsed cases in the build's proof, not
surprises.

## The wake surface (GR #1855)

Nothing woke the orchestrator when the record
changed, so the chain's own principle now applies to
its orchestrator: the writes themselves wake main.
The surface stands in `domainwake/` —
`wake_entries`, one row per event of the classes
main's job turns on, written by the occasioning
write in its own transaction: a blocker-class card
entered (carrying the board's priority vocabulary,
or a native blocked-by entered against standing
work), a pull request opened by an out-of-house
worker (judged from the delivery's facts: the
house's seats open from `seat/` branches in the base
repository), a worker standing stopped (a relay ask,
a death, a flag stop), and a finish whose seat
stands unrefilled — the refill loop's own unfilled
outcome, announced in its transaction, no second
detector beside the loop.

The rows are the record, not the wake. The wake is
the NOTIFY each occasioning write fires on the wake
channel (`gameright_wake`) inside its own
transaction, delivered at commit with a key payload,
and main's consumption is a standing listener
(`WakeListener`, the relay's proved shape) that
hands each arrival's row to its caller. The last hop
into main's chat is an arrival in the house's
event-hook form — a hook standing on the listener,
whose write on an event fires main's attention — and
standing that hook is main's act, sequenced on this
build's landing. Every row ends by its disposition,
acted or named as no-act with its reason
(`dispose_wake`); the read layer carries the rows as
the `wake_entries` panel and a member of the composed
document, standing open until their disposition
lands.

## The checks carriage (GR #1852)

A pull request row's `checks` carriage is written by
one writer — the GitHub ingress's check_run handler —
and its targets are derived from the delivery's own
facts in two forms: the delivery's named targets, and
the standing rows in its repository whose head is the
run's `head_sha`. The named form is GitHub's
association, computed against the PRs standing open,
so it ends at a PR's close; keyed on it alone, the
carriage froze at the merge instant (PR #1824's row:
eight runs standing queued, their completions
arriving named to no one, the canonical read holding
all thirty settled). The head form survives the
merge: a run settling after it lands its fact on the
row it belongs to, in the delivery's own transaction
— the writes remain the triggers, no poll added, no
outbound read on the path.

## The Grok Build driver's conformance (GR #1851)

The Grok Build driver (`gameright.signal.grokdriver`)
runs nowhere in the live system — no runner, unit, or
charge in the deployment wires it, on either
consumption path. The conformance leg
(`tests/test_grokdriver_conformance.py`) keeps the
comparison against the final schemas current until
the day the wiring is stood up: it stages the
driver's fixture store, runs the Monitor and the
Adapter over it with every derived event routed
through the domain serve, and judges each output
form against the classification the drift audit (GR
#1742's face) established. `worker.started` and
`worker.finished` land — their rows read back from
the domain tables. Three forms stand in the check's
named remainder set, no more and no fewer:
`worker.activity` and `worker.screen`, answered
`unmapped` by the routing — the journal-only data,
the cut's named remainder — and `surface.record`,
for which the routing holds no branch, its append
target a journal the domain composition does not
open. The leg fails, named, when a landing form
loses its home, a remainder gains one, an unnamed
form appears, or a classified form stops deriving;
its teeth specimens prove each failure form against
stub routings, so the teeth are shown, not asserted.
The wiring itself — a Surface Monitor over the
domain layer — is not this leg's to build; the
leg's whole act is that the silence cannot be
mistaken for health when it comes.
## The Author's ingress route (GR #1730)

The Author's own ingress stands in `domainingress/`:
a separate route inside the livestream work, as the
design of record carries it — her input processed into
safe and condensed output, displayed only while the
livestream is running. It is not one of the three
signal ingress points and it writes no state about the
house's work: its one write is the display record of
her word, a row in `sanitized_texts`, the separate
table she directed — carrying the ref of the ledger
entry the text was generated upon — which the page
reads in place of the source rows. The route is not a
page control, and nothing in it sets the livestream's
state: the display read takes the viewing state as it
is given, and off means absent — the rows are not
returned at all.

The processing is three mechanical acts, in order. The
**safety screen** runs on the input as it enters and
again on the condensed output before it is stored: a
closed set of credential-shaped pattern classes,
matched mechanically, each match replaced by a marker
naming its class — a matched value is carried nowhere,
not even into the processing's own record, so a
credential-shaped string reaches the stored text by
neither path. The **condensation** is light and
deterministic: whole sentences kept in order under the
route's declared word budget, a single over-budget
sentence trimmed at a word boundary. Her fidelity
waiver for this output stands — an abstraction is
acceptable, it needs only to tell viewers what is
happening(ish) — so the condensation is an extract,
not a paraphrase, and no model stands in the route.
The **ambiguous-case check** runs over the processed
output: a general check for the closed figure-flags
set the schema enforces on the row
(`domainschema.FIGURE_FLAGS`), one table row per flag,
the 🤦 its first member (`facepalm`) and not its
purpose. A marker the condensation or the screen
removed lands no flag. Detection stands at processing;
the flourish effects stand at display, the page's act,
wired from the row's flags and the read layer's
figures accounting, a count over the rows carrying a
value. No separate watcher exists for the check — the
route's one write act is the whole path, which is the
cure for the retired facepalm poller's form (GR
#1566).

The write stands in the domain layer's discipline:
one input, one transaction, the row inserted and
`pg_notify` fired inside it on the domain channel with
a key payload, delivered at commit — and the read
layer's presentation trigger stands on the table
beside it, so a landed row wakes the prepared state's
refresh, the received-message notice the page's
viewers stand under. A redelivery of the same ledger
entry writes nothing and fires nothing: the standing
row is that entry's record, and reprocessing is not a
route act.

What this build does not carry: the live stream and
the live deployment — the cutover (GR #1769) stood the
new layer up live, and wiring this route into the
livestream work's own machinery is beyond this build,
untouched.
=======
## Topic pages

| Page | What it answers |
| --- | --- |
| [presence.md](signal/presence.md) | Presence is automatic |
| [journal-record.md](signal/journal-record.md) | The journal is the record: the event envelope, the viewer line, the work label and the GUIP phase |
| [board-doors-and-grouping.md](signal/board-doors-and-grouping.md) | A worker's door, the groupings the supply names, and the composition of a column |
| [board-views.md](signal/board-views.md) | The level of detail, the lane head, the current-work view, tags, movement figures and the bottom panel |
| [panel-system.md](signal/panel-system.md) | The panel system, the Workers monitor and the Board panel |
| [triggers.md](signal/triggers.md) | The triggers view, triggers in the graph, routing, failed firings, receipts and fire-condition scope |
| [trigger-census.md](signal/trigger-census.md) | The census of named triggers and the deployment-side producers |
| [livestream-mode.md](signal/livestream-mode.md) | Livestream mode, recording, and the app screen's text on the board |
| [standing-state.md](signal/standing-state.md) | The standing state the board is served, the Postgres backend, the legacy feed and connection supervision |
| [pr-verdict-read.md](signal/pr-verdict-read.md) | The pr-verdict read (GR #1698) |
| [typed-store.md](signal/typed-store.md) | The typed store (GR #1565) |
| [claiming-at-the-trigger.md](signal/claiming-at-the-trigger.md) | Claiming at the trigger (GR #1729) |
| [worktree-assignment-pool.md](signal/worktree-assignment-pool.md) | The worktree assignment pool (GR #1731, #1958) |
| [github-access-token.md](signal/github-access-token.md) | The GitHub access token (GR #1586) |
| [resource-monitor.md](signal/resource-monitor.md) | The Resource Monitor: one resource queue system (GR #1726) |
| [pieces-adapters-and-runtime.md](signal/pieces-adapters-and-runtime.md) | The pieces: adapters and the worker runtime |
| [pieces-surface-monitor.md](signal/pieces-surface-monitor.md) | The pieces: the Surface Monitor (GR #1724) |
| [pieces-router-reconciler-measures.md](signal/pieces-router-reconciler-measures.md) | The pieces: the router, the reconciler, the measures and derived signals |
| [pieces-staffing-and-board-reconciler.md](signal/pieces-staffing-and-board-reconciler.md) | The pieces: the staffing runner and the board-state reconciler |
| [pieces-flags-and-unclosed-workers.md](signal/pieces-flags-and-unclosed-workers.md) | The pieces: the reconciler's flags as journal events, and the unclosed-worker cures |
| [pieces-flag-stop-gpu-and-review.md](signal/pieces-flag-stop-gpu-and-review.md) | The pieces: the flag stop, the GPU lane's account and the review capture |
| [surface-adapter.md](signal/surface-adapter.md) | The Surface Adapter (GR #1723) |
| [surface-realizer.md](signal/surface-realizer.md) | The Surface Realizer (GR #1725) |
| [conventions.md](signal/conventions.md) | The conventions |
| [setup-shipped-surface.md](signal/setup-shipped-surface.md) | Setup is a shipped surface |
| [reported-path-only-ingress.md](signal/reported-path-only-ingress.md) | The reported-path-only ingress |
| [figure-reconciliation.md](signal/figure-reconciliation.md) | The figure reconciliation pass |
| [merge-event-regeneration.md](signal/merge-event-regeneration.md) | The merge-event regeneration |
| [write-side.md](signal/write-side.md) | The write side (GR #1765) |
| [corpus-population.md](signal/corpus-population.md) | Corpus population at initialization (GR #1772) |
| [consumption-wake-and-reread.md](signal/consumption-wake-and-reread.md) | Consumption: wake-and-reread (GR #1768) |
| [shadow-discipline.md](signal/shadow-discipline.md) | The shadow discipline and the assignment record (GR #1187) |
| [house-order.md](signal/house-order.md) | The house order (GR #1558) |
| [reconciler-noticing-and-launcher.md](signal/reconciler-noticing-and-launcher.md) | The reconciler noticing and the launcher (GR #1822) |
| [current-set.md](signal/current-set.md) | The current set (GR #1843) |
| [domain-serve.md](signal/domain-serve.md) | The domain serve (GR #1769, GR #1813) |
| [relay.md](signal/relay.md) | The relay (GR #1821) |
| [wake-surface.md](signal/wake-surface.md) | The wake surface (GR #1855) |
| [checks-carriage.md](signal/checks-carriage.md) | The checks carriage (GR #1852) |
| [grok-build-driver-conformance.md](signal/grok-build-driver-conformance.md) | The Grok Build driver's conformance (GR #1851) |
| [authors-ingress-route.md](signal/authors-ingress-route.md) | The Author's ingress route (GR #1730) |
>>>>>>> origin/main
