# The surface-activity read (GR #2753)

Status: current plan
Read when: signal — The surface-activity read (GR #2753)

A surface's footprint — what it has actually done in
the layer, route by route — stood as a fact no read
could answer: the layer held every record the answer
needs, and answering took a hand census over its
tables (leg B's stall priced the species: the
question what the grok-bot surface had done since
its enrolment took an Audit seat a sitting over the
raw tables). The surface-activity read is that
answer stood in the system's own form: one
derivation in the read layer, read by one command,
so the next footprint question is one read's answer
in seconds.

## The derivation

`standing_surface_activity`, a view in the read
layer's standing view family, applied by
`apply_read_layer` beside `standing_chains` — the
chain record's form (GR #2575): the view is the
derivation's only home, and its readers derive
nothing themselves, so a desk's read and any panel
the serve composes from the same view cannot
disagree about a surface's footprint.

One row per (surface, instance, route), carrying:

- `recorded` — whether the layer records the route
  at all;
- `acts` — how many acts stand;
- `last_act` — the last act's moment;
- `pending` — for the deliveries-ack route, how
  many addressed rows still stand undelivered.

## The routes and their records

- **observations** — `surface_observations`. The
  serve stamps the verified surface into the write,
  and the source key's standing form opens with
  that surface's key; a persona's acts stand under
  its host's prefix with the persona named in the
  key's second segment. Last act is the latest
  `observed_at`.
- **deliveries ack** — `deliveries` rows addressed
  to the surface with `delivered_at` standing, in
  the layer's two address forms: the direct form
  (the addressee naming the surface's key or one
  of its persona keys) and the desk form the
  standing population mostly stands in (the
  addressee empty, the desk naming a desk the
  surface or its personas carry — a persona desk
  shared by the host's personas attributes to the
  host at its own instance, the split being no
  surface's to derive). `pending` counts the
  addressed rows still undelivered, stated beside
  the ack because an unacked delivery standing is
  the shape a footprint question asks about first.
- **deliveries written** — `deliveries` rows whose
  sender names the surface's key or a persona key:
  a surface's delivery writes, the reply leg among
  them.
- **publish, deliveries read, claims read, the
  signed /state read** — unrecorded. A publication
  lands as the records it writes (worker rows,
  trigger rows, resource entries) and none carries
  its publisher; a serve read leaves no row at all,
  and the layer keeps no serve access log. The view
  states each of these routes as a row with
  `recorded = false`, and the command prints it as
  unrecorded — never as a zero, which would claim a
  silence the layer cannot prove. The set's cure (a
  serve-side access record; a publisher stamp on
  the published acts' writers) stands filed as
  GR #2760; this read carries the unrecorded
  statement as its form until that card lands.

## The instance grain

An act attributed to a persona stands under its
host surface with the persona's key as its
instance; every other act carries the surface's own
key. One instance per kind stands today. The grain
is the field the instance design (GR #2743) fills
with its instance key when it lands; the view's
shape does not change then.

## Silence

The view carries `last_act`; the command derives
the silence — the read's moment, taken from the
layer's own clock in the same read, minus the last
act — and prints the bare span. No per-route
expected cadence stands designed for these routes,
so the first form carries the bare span; a cadence
comparison stands as a named extension when a
cadence is designed. The surface's enrolment moment
prints in the read's header, so the window's edge
stands beside the figures.

## The ask

`gameright signal activity` — with a surface named,
its seven route lines; with none named, one summary
line per surface; `--all` carries every surface's
route block, and `--instances` the per-instance
rows in place of the surface aggregate. The default
output is the verdict form, per the Author's output
principle: the asked surface's routes in a handful
of lines, the whole population behind a flag.
