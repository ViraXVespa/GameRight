# The chain record (GR #2575)

Status: current plan
Read when: signal — The chain record (GR #2575)

A chain is a course of work that outlives the chat
that composed it: legs in a stated order, worked by
successive seats and surfaces across time, ending at
a stated done condition. GR #1954's programme names
the defect the form retires — the pre-handover chain
of 2026-12-24 stood as a composition in a comment on
GR #1942's face and in the main chat, and four seats
carried it in succession, each brief a re-composition
by hand of a whole no record held. A chain record is
that composition stood in the domain store: authored
once by the act that composes it, read whole by any
surface that takes the chain up, its state a
derivation and never a recollection.

## The authored record

Three tables, stood by the composing act. The
composition is authored data — it stands in the
store the way the assignment record stands, not
derived from the board the way a grouping is: no
upstream record carries a chain's order, so the act
that composes the chain is its source, and the
record it writes is the chain.

- `chains` — one row per chain: its stated `name`
  (unique), the authoring `desk` (named by its
  repository, the house's rule), its
  `done_condition` — the chain's clear state, stated
  in the composer's words — its `source_ref` (the
  record the composition stands from, in the layer's
  ref form), and its `authored_at`. A history twin
  stands beside it: a chain grows by amendment, as
  the pre-handover chain grew across its face's
  restatements, and an amendment updates the row in
  place while the twin carries the prior version —
  the growth is itself a record, never an overwrite
  without a past.
- `chain_legs` — one row per leg: its chain, its
  `position` (the leg's place in the stated order,
  unique per chain), its `name` (the leg's stated
  name — "leg 0", "leg 3's push", or the course's
  own name where the composing record numbers no
  leg), its `subject` (what the leg is, in one line),
  and its `refs` — the leg's own records, each naming
  a kind (`issue` or `pull_request`), a repository,
  and a number, resolvable against the layer's own
  tables. The refs are the only ground the leg's
  state derives from: a leg is its records, not its
  composer's account of them.
- `chain_joints` — one row per joint, standing
  between two legs of one chain, named by their
  positions; a joint is not only between neighbours.
  Its `kind` is one of a closed set: `sequence`
  (mere order — nothing passes but the turn),
  `succession` (the work hands from one seat or
  surface to another, and the context's route is
  the joint's substance), `run-out` (work in flight
  finishes under its holder before the chain
  proceeds past it), `absorption` (a leg's standing
  seat is stood down and the leg is taken into
  another's course), `waits-on` (the later leg's act
  waits on the earlier leg's completion), `feeds`
  (the earlier leg's product is the later leg's
  input), and `proof` (the later leg's landings
  stand as the earlier leg's proof). Its `carries`
  states what passes, in one line — the ruling, the
  context route, the condition. A joint is a record
  in its own right: the pre-handover composition
  restated its joints in prose at every growth
  because no record held them; here the joint the
  composer states is the joint every later surface
  reads.

No state stands on any of the three tables. What a
composer authors is the composition — legs, order,
joints, the done condition. What the chain has come
to is derived, below, and a hand-kept state column
on an authored row is refused by the form: it would
be a second account of the legs' records, standing
beside the records it claims to summarize.

## The derived state

The read layer derives the chain's standing form
(`standing_chains`, beside `standing_groupings` and
`standing_orders` in the board views), one row per
chain carrying the whole chain as its document: the
chain's fields, its legs in stated order with their
derived states and their refs' standings, and its
joints. A prepared panel (`presentation_chains`)
carries the view into the composed standing state
as its `chains` member, so a surface reading the
served state takes a chain up whole from the store,
as it takes groupings and orders today.

A leg's state derives from the records the leg
itself produces — each ref read against the layer:
an issue ref stands terminal when the issue stands
closed; a pull-request ref stands terminal when the
PR stands merged or closed. The leg reads `landed`
when every ref it names stands terminal; `in-course`
when some ref stands terminal, or an open ref stands
claimed — work has taken the leg up; and `unstarted`
when no ref stands terminal and none claimed. The
chain's state derives from its legs in stated order:
`clear` when every leg stands landed — the done
condition met as a read, in the composer's stated
terms — `in-course` when any leg stands landed or
in course, and `unstarted` otherwise; and the read
names the chain's current leg, the first leg in
stated order not landed, which is where a successor
surface takes the chain up. The derivation reads
only the layer's own rows: a chain whose legs' work
stands on the board and in the landings reads its
state from those records, and a ref the layer does
not carry stands unresolved in the read, named —
never silently landed, never silently dropped.

## The acts

`gameright signal chain` carries the form's two
acts. `stand` is the composing act, in the
assignment record's grain: a stated composition — a
file the composer writes, carrying the chain's
fields, its legs, and its joints — stood
idempotently. A chain standing in the stated form is
left untouched; a form that has moved is updated in
place, the twin carrying the prior version; a ref
naming a repository that does not stand in the layer
refuses the act, naming it — the corpus is the
record's ground, and the act mints no repository
row. The act returns its own read-back: the chain as
the derivation reads it, not the writes. `read`
composes one chain whole from the store — or every
standing chain's summary where none is named — in
the read the panel carries.

## The boundaries

The form stands beside two standing forms and a
retired one, and is a second generation of none of
them.

A **grouping** composes cards under one umbrella
issue: authored on the board, derived one-way into
the layer, and consumed by one seating draw — its
life is the draw, and its members are cards. A
chain's legs are courses of work — a card, a PR, a
phase — in a stated order across time, authored in
the store by the composing act, and consumed by
successive surfaces taking the chain up whole,
repeatedly, until its done condition reads clear.
Different subject, different authoring home,
different consumer, different death; no table and
no derivation is shared.

A **standing order** is a constraint on draws:
board-authored, its terms carried as labels, judged
by the refill consumer at draw time. It carries no
course and no state of work. A chain constrains
nothing and is judged by no draw; its reader is any
surface that picks the work up. The two forms touch
only by reference — an order may name a chain's
work in its exceptions, a chain's leg may name
cards a grouping also carries — never by derivation.

The **successor-declaration chain** (GR #1187's
form, retired on GR #1927's evidence) chained cards
by a declaration standing on a card — a card naming
its successor. No declaration on any card stands in
this form: legs are chained by the composition
record alone, and the retirement stands untouched.

## The first specimen

The pre-handover chain (2026-12-24) stands in the
form as its first specimen, stood by the act against
the live layer from GR #1942's face — its legs,
order, and joints as that record states them, no
leg invented and none dropped — and read back from
the store: every ref standing terminal in the
layer, the chain reading `clear` on its stated done
condition. The specimen's composition is the
record's, and its state is the derivation's, which
is the programme's whole claim in one standing
example: the composition a surface reads is the
record's, and the state it reads is a read.
