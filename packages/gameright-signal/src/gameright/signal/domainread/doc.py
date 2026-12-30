TEXT = """The read layer (GR #1767): the settled SQL design's
composition, standing where the standing projection
stood.

The design of record is the Author's locked draft of
2026-12-22 (GR #1760's working paper). Its read form
runs in two storeys, and the distinction between them
is the Author's own correction (2026-12-22, verbatim:
"Well... Nothing should have to rebuild on draw...
Does python not have MVVM or something?"):

- **The views are the model-side composition.** A
  plain view is the one-read composition — the query
  runs at read time over the live tables, so it cannot
  go stale and there is nothing to maintain. This is
  the form the Author directed in December and the
  journal system retired: the per-panel views
  composing workers, items (their claim state read
  off the issue rows), pull requests, triggers, flag
  stops, the finished Jobs, the resource panel, and
  figures from the tables, each panel reading alone
  where a panel reads alone. The whole-state
  composition stands on the prepared side of the
  line (GR #2551, stated with the refresh below):
  ``standing_state`` aggregates the prepared panels
  in one SELECT, so the document a surface draws is
  one refresh's generation whole.
- **The prepared presentation state is what a surface
  draws from.** The ViewModel in the pattern's terms:
  materialized views over the composition, held ready
  and refreshed when the model changes, so a draw is a
  bind to prepared state, never a computation.
  Relations — the desk/Orchestrator/worker relations
  the assignments table names — are placed in the
  prepared state at refresh, read from the table that
  dictates them, not reconstructed from the parentage
  chain for display.

The refresh is the database's own machinery, not a
fold beside the writes. PostgreSQL cannot refresh a
materialized view inside the transaction whose change
it would carry, so the mechanism is the design's own
notification shape: a trigger on each composed table
fires ``pg_notify`` with a small key payload — the
table's name — at commit, and a listener in the
serve's neighbourhood (:class:`PresentationRefresher`)
wakes on the notice and refreshes. The refresh is the
database recomputing its own view definitions; no
Python code derives any row of the prepared state.
Each refresh stands recorded in
``presentation_refreshes`` — its generation, its
moment, and the keys that drove it — so a surface (and
a test) reads the refresh's own record to know the
prepared state moved, never a timing.

The refresh's shape (GR #2551, priced from
GR #2420's closing census): a cycle recomputes the
panels its keys reach, no more. Which panels those
are is read from the database's own dependency
graph — each panel's stored query walked to the
base tables it stands on — never a hand-kept list
beside the views to drift as they evolve; a key
naming no notified table (the marks a stand lays
down) recomposes the whole set, and the composed
state stands in every cycle that moves a panel.
And the composition itself stands on the prepared
panels: ``standing_state`` aggregates the panels'
stored rows, so the state panel's refresh pays the
document build alone and the document is one
generation whole — the form this replaces composed
from the standing views and re-derived every one
of them in the same cycle that had just prepared
them, half the cycle's measured cost standing in
that second derivation.

The serve's compositions stand here as the reads the
serve answers from: :func:`read_state` (the prepared
state whole, in one request, with the refresh record
that stands under it), :func:`read_panel` (one panel
of the prepared state), :func:`read_census` (the
census as a query — indexed aggregates over the
domain tables, no maintained count anywhere), and
:func:`pr_verdict` (one pull request's verdict
composed from its row's ``checks`` — the per-run facts
the write side lands on the row, judged with the
house's green vocabulary). Every one of them answers
from this layer alone: no journal, no projection.

The page's read stands on the same principle
(GR #2776, the Author's words of 2026-12-29:
"Like... The models for your View Models should
be the db itself."): no composed document
re-models the layer for the page. Each picture
the page draws binds a view — the standing views
where their shape is already the picture's, and
the page's binding views (``panel_views_page``)
where a picture needs a shape the layer did not
yet carry: its columns named in the definition,
its bound the definition's (a current window,
never the history). The views stand on the
prepared panels, and :func:`read_page_state`
places their rows under the serve's public
answer untouched. The maintained projection
this replaces — a public document composed in
Python at each refresh and stored for the read
(GR #2420, slice 3) — stands retired whole: its
table is dropped by the apply, and no second
generation stands beside the bindings. The
privacy marks pass moved to the read with it:
the serve's public leg reads the layer's marks
record at read time through
:func:`read_layer_marks` (written by the
derivation through :func:`store_layer_marks`,
replaced whole at each derivation), so the
censorship is the layer's, never the answering
serve's own standing — and where no record
stands the public read refuses by name rather
than answer uncensored.

The history window (GR #2420, slice 4) stands on
the two views behind the issues and pull-request
panels: ``standing_issues`` and
``standing_pull_requests`` carry open rows whole
and terminal rows — closed issues, closed or
merged pull requests — only within a stated tail
of their terminal stamp: an issue's ``closed_at``,
a pull request's ``merged_at``, each with the
row's own ``updated_at`` standing behind a stamp
the record did not carry (a closed-unmerged pull
request carries no ``merged_at``). A terminal row
carrying no stamp at all stands — unplaceable in
the tail, rather than cut by it. The tail is
twenty-four hours: the Board's Recently-closed
view reaches terminal items whose last work
movement stands within the hour, and the tail
stands a day past that reach, so a row outlives
every view that can draw it and every wake-driven
reader that acts on its close. The window reads
over an indexed order — ``(state, closed_at)`` on
issues, ``(state, merged_at)`` on pull requests —
so the read's cost stands where the tail puts it
while the tables keep the epoch. The store is
untouched: the base tables and their history
twins keep the epoch whole, the conditions
derivations read the base tables as they always
have, and the status packet's own views
(``standing_status_issues`` and its sibling) stand
outside the window by their own statement. What
the window bounds is the read the panels and the
composed document draw from. How long the twins
keep everything — the retention question — stands
open on GR #1760; this build settles none of it.

What stands here is the layer and its proofs only: no
writer fills these tables (the write side is
GR #1765), no consumer is re-homed onto the reads
(GR #1768), the page build that draws from the
prepared state is GR #1732's — it resumes against this
build, and the tie stands recorded on both faces — and
nothing here touches a live deployment. The draft's
four open questions stand open; this build settles
none of them. The census carries no materialized
count: no count in this layer has been measured hot,
and the draft names a materialized count an exception
to be stated where measurement names it — none has.

The notification set is the tables the composition
reads. ``samples`` stands outside it by design: the
series is a sibling read with its own cadence, not a
panel of the composed state, and a sample's landing
changes nothing a draw binds.

The work_records panel (GR #1786) completes the
composition as landed: the settled design names the
Job's record — worker, item, desk and door as they
stood, started and finished, outcome, proof — as
what the Board's recently-completed tab reads, and
the panel stands in its siblings' form, one row per
finished Job, newest finish first: its plain view,
its prepared panel, its member in the composed
document. GR #1732's tab binds the member as it
stands; no page change rides this build.

The noticing (GR #1822) stands in this layer as two
further panels and a mark on the worker row:

- **The conditions** (``standing_conditions``): the
  standings the reconciler exists for — the four
  conditions its branches picture, stated in the
  corrected audit's plain words, and the launcher's
  death condition beside them — each standing
  instance one row, countable and named, whether or
  not the corresponding branch can see it. A
  condition is a fact about the record as it stands,
  not a count of a pass's firings: the branch-visible
  forms (a holder standing finished in the tables)
  and the audit's proved unseen forms (a holder gone
  in the world, its row standing open) stand in the
  one view, each row's ground stating which form it
  is. The kinds carry their responses on their face
  (GR #2046): the pass fires heavy-job-overrun,
  census-disagreement, quiet-seat-residue, and
  stale-course as standing-condition wakes; it
  corrects unclosed-end and the finished forms of
  the four conditions in its own transaction; the
  rest stand pictured only, each with a named
  consumer — died-unexpectedly (the desk's revival
  rule), the four conditions' died and aged forms
  (pictured under the death), order-nonconformance
  (a judgement, taken by a reader), and
  wake-undisposed (the wakes' own consumers, named
  past their hour rather than fired, since firing
  it would write a wake about a wake).
- **The corrections** (``standing_corrections``): the
  reconciler's own corrections, persisted by the
  pass in its correction's transaction
  (``reconciler_corrections``), carried newest first
  with their grounds — the shrinkage of the
  reconciler's reason to exist, readable at a glance.
- **The aged standing on the worker row**: a worker
  standing open with no sign of life carries the
  fold's stale mark (GR #1365, carried into this
  layer below) on its row — ``stale``, with
  ``stale_since`` its last movement — and a died
  worker's row carries its ``exit_state``. The page
  consumes both from the row as the layer states
  them and derives neither (GR #1818's boundary,
  closed by this build).

"""
