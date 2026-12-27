# The pieces: the staffing runner and the board-state reconciler

Status: record
Read when: signal — The pieces: the staffing runner and the board-state reconciler

The record of the journal generation's staffing runner
and board-state reconciler. The standing staffing form
is the domain layer's derivation — the assignments,
the refill course, the consumers that read them — and
the triage flags' standing channel is the domain
layer's standing conditions and wakes, not the
journal. What follows stands as the generation's own
account.

- **The staffing runner** (issue #1164) is the pool-staffing
  signal's standing cadence in the house deployment: a
  supervised runner beside the deployment's other pollers, one
  evaluation every five minutes. It stands on the VM side of
  the deployment, because the board reads are native there —
  the evaluation reads the boards through the VM's
  authenticated `gh` — and the journal is reached through the
  deployment's own routes: the served read (`GET /tail`) for
  the fold, the publish route (`POST /events`) for a firing's
  append. Two consequences stand named: the runner keeps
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
