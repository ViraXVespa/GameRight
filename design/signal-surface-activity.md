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
  signed /state read** — `serve_access` (GR #2760):
  the serve's own access record, one row per
  verified act naming the route, the presenting
  surface's verified key and the moment, written by
  the serve at the act's own point, best-effort in
  the receipts rule's form — the record is a log,
  never a gate on the act it records. The publish
  row is the publisher stamp's home: it carries the
  verified ingress as its surface and the event type
  as its detail. The stamp stands there rather than
  as a column on the rows a publication writes,
  because those rows stand rewritten by many writers
  across their lives and a column would name at most
  their last writer as a false whole. A signed
  /state read records on both its answer forms (the
  standing document and the not-modified answer);
  the public leg — no credential presented — records
  nothing, and an unverified presentation records
  nothing: the record names verified acts. These
  four routes stood `recorded = false` in this
  read's first form (GR #2753) — the layer recorded
  the acts a publication writes but not their
  publisher, and kept no record of a serve read at
  all; the view stated the fact as a row, never as
  a zero. GR #2760's landing retires that statement.
  The counts stand from the record's adoption
  forward: no backfill stands, because a backfill
  would fabricate a record the layer never kept.
  The record is a traffic log, not a standing state:
  its rows are written once and never rewritten, and
  their retention stands under GR #1760's open
  history question, as the host-samples series'
  does — the record grows at its traffic's own
  order (the layer's reads in this act priced it
  bounded above by roughly 8,000 rows a day at
  standing rates).

## The enrolment standing (GR #2851)

Each surface's block carries its enrolment standing
beside the footprint: the derived standing, the
moment its primary record carries, and the source
it derived from — from `surface_enrolments`, the
append-only record the enrolment derivation keeps
(`domainenrolment`, in the Surface Monitor's
derivation form), read through
`standing_surface_enrolments`, the record's
current-standing view.

The derivation's legs match the places the
enrolment's moments stand as primary records. The
registry leg is stamped by the registry's own acts
— a first verified presentation's enrolment, a
claims enrolment, a persona's enrolment at its
host's presentation, a revocation — in the act's
own statement, at the stamp's own moment; a
baseline pass carries the standing rows' moments
into the record for the surfaces enrolled before
the stamps landed. The store leg derives from a
surface store's standings on the host where the
store stands — the credential record's write moment
(the last issuance) and the standing token's expiry,
read for those standings alone, never a token
value: a write moment not yet derived lands as
renewed at the write moment, and a standing expiry
the derivation's moment has passed lands as expired
at the expiry. Its standing caller is the
deployment's Monitor cycle, on each host where a
store stands.

A cloud surface's store leg stands unobserved in
this read — its tokens are minted per request and
no store stands on any host the derivation reads —
stated as a named silence, never a zero and never a
guess. And a moment no primary record carries
derives nothing: the enrolment moments of
2026-12-28/29 that stood in no record (the store
overwritten, the layer's row unmoved) stand as the
record's stated boundary, filed as GR #2853 — from
this record's landing forward, no enrolment moment
of a surface the legs reach stands unrecorded.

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
