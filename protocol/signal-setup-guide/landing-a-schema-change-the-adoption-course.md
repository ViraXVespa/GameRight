## Landing a schema change — the adoption course

A landing that changes the domain schema is not done when
its PR merges. The code reaching a deployment is only the
first half of the act; the deployment still runs the schema
it stood up with, and the serve composes its state from
that schema. Until the new schema stands in the live
database, the landed code and the deployment disagree —
and the disagreement surfaces at the serve, as a page that
answers wrong or not at all.

The course, both halves named in the landing's report:

1. **The schema step.** Against the live database, in the
   landing act itself: `domainschema.apply_schema(db)`
   applies the schema the landed code carries, and
   `domaininit.apply_read_layer_or_refuse(db)` stands the
   read layer up over it — or refuses, naming why, rather
   than leaving a half-applied layer standing.
2. **The serve's restart.** The running serve holds the
   composition it started with; restart it on the landed
   code and the applied schema, and read the deployment
   back — the state answers, and the generation it reports
   is the landed one.

Neither half is a follow-up. A landing report that names
only the merge has stated the first half of the act.

The specimen is GR #1957 (2026-12-24). Its code reached
the laptop serve on the deployment update, but its schema
step had not been performed, so the presentation
composition failed against the pre-change schema: `/state`
answered 502 through the page's public route while the
serve itself stood reachable. The cure was the desk
performing the adoption by hand — the schema applied
against the live database, the serve restarted, the page
verified through its own route. The course above exists
so that act is part of the landing, never a rescue after
it.
