## Landing a schema change — the adoption course

A landing that changes the domain schema is not done when
its PR merges. The code reaching a deployment is only the
first half of the act; the deployment still runs the schema
it stood up with, and the serve composes its state from
that schema. Until the new schema stands in the live
database, the landed code and the deployment disagree —
and the disagreement surfaces at the serve, as a page that
answers wrong or not at all.

The course stands as machinery (GR #2048). On a
code-changed cycle the deployment update performs both
halves itself, in the course's order:

1. **The schema step.** Between the install and the
   restart, the update fires `gameright signal
   adopt-schema`: `domainschema.apply_schema(db)` applies
   the schema the landed code carries — under the apply's
   advisory lock (GR #2016), so a twin adoption waits and
   lands as a no-op — and
   `domaininit.apply_read_layer_or_refuse(db)` stands the
   read layer up over it, or refuses, naming why, rather
   than leaving a half-applied layer standing. The apply
   closes by writing the schema's standing record in its
   own transaction: the fingerprint of the statements the
   database adopted, their count, and the moment. The
   command reads the record back against the fingerprint
   the code carries; disagreement is the step's failure,
   named in the update's own failure form, and the cycle
   retries it as it retries any failed step.
2. **The restart.** The update's standing restart carries
   the consumers and the serve onto the landed code and
   the applied schema; the deployment reads back as it
   always does.

No desk hand stands in the path. What watches the path is
the read layer's own noticing: `standing_conditions`
pictures `schema-unadopted` whenever the standing record's
fingerprint differs from the fingerprint the deployed
code carries — a schema amendment landed but unadopted
stands as a condition, read by the desk, cured by the
adoption act itself.

The hand form stands as the course's rehearsal and the
named failure's cure: `gameright signal adopt-schema` run
by hand against the live database performs the same act
the update fires. A landing report names the merge and
the adoption's read-back — the standing record's agreement
— as one act's two halves.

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
it; GR #2166 (2026-12-27) is its second specimen — the
live schema had never adopted the landed
standing-condition amendment, and the adoption again ran
by a seat's hand in the cure's course. GR #2048 retires
the hand act: the update carries the adoption, and the
record it writes is the evidence the next reader checks.

## The server-administration leg — the server's own lines

The adoption course carries the schema; the server's own
configuration — its settings and its extensions — stands
under a sibling leg (GR #2420, slice 5). Until the leg
stood, a deployment had no standing non-admin route to
its own database server's configuration: installing one
extension took a bootstrap window, a dedicated admin role
created in it, and the Author's hand at a credential
prompt. The bootstrap stands once; the leg is what makes
it once-only.

The leg's form mirrors the adoption course's. The
deployment's server lines stand **declared** in
`server-config.json` in the deployment directory — the
service's name, the restart route, the settings, the
extensions with their grants — and on a code-changed
cycle the update fires `gameright signal server-config`
beside the schema step: the declared lines applied
idempotently through the admin credential the bootstrap
left in the deployment's credential store (read
in-process, never printed), a postmaster-context change
taking the service restart in the same act through the
declared route, and the standing state — the running
settings, the extensions with their versions, the grants
held — read back as the act's evidence. A deployment
whose lines already stand changes nothing and passes
naming no change; where a restart is owed and no route
stands, the act refuses in plain words naming the owed
restart, the applied lines standing applied, so no
half-applied state stands silent. Run by hand, the
command is the leg's rehearsal form, as the adoption's
is. A server line is thereafter a configuration line the
deployment carries: a window act declares it, the cycle
applies it, and no admin-context window stands in any
later path.
