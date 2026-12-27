# The Surface Realizer (GR #1725)

Status: record
Read when: signal — The Surface Realizer (GR #1725)

The record of the journal generation's outbound half.
Its dispositions stand on GR #1725's face (comment
7938604831): the board router and the reconciler
re-homed, the wiring consumer retired under this
design. The standing system carries the functions in
the domain layer's consumers — the BoardRouter, the
DomainReconciler, the WiringConsumer — and the Realizer
itself stands as the journal layer's module, with no
domain form (the Surface Monitor piece's statement).
What follows stands as the generation's own account.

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
