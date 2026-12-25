## The dispatch records: `gameright status dispatch` and `gameright status dispatch-check`

A dispatch that carries the owner's direction used to
leave the coordinator's head as prose: her words quoted
from memory, the gloss fused with them, and nothing
downstream able to tell where her sentence ended and
the coordinator's began — the relay-widening failure the
house's records doctrine exists to prevent. The dispatch
record is the artefact that carries the dispatch
instead: one changelog-shaped entry per
direction-carrying dispatch, in the watching tree's
dispatch store (`dispatch.d` at its root, or the path
design/status.yaml declares under `dispatch:`, layered
top-level / profile exactly like `gates:`).

Each entry carries the fields on its face: an
`Authority` citation and, under it, her words verbatim
as a blockquote; the `Target`; the `Date`; the `Gates`
consulted, each with its state at dispatch time; and
the scope under its own `## Scope` heading — the
coordinator's gloss, labelled as the coordinator's,
never fused with the quote. Records cover
direction-carrying dispatches only, for new programmes
only — the store is never retrofitted onto dispatch
history.

**Quote resolution is the gate.** `gameright status
dispatch --entry <file>` renders the brief from one
entry, and renders it only after the entry's quote is
found in its cited source **character for character, in
that run**: a GitHub issue, pull, or comment URL (read
through `gh`), or a `file:PATH[#L<a>[-L<b>]]` citation
resolved against the watching tree. On a pass the brief
prints her words first, under their citation, then the
gloss under its own label. On any failure — the quote
not carried by the source, the citation unresolvable,
the entry defective, the source unreadable — the render
**refuses in plain words and no brief exists**: the
refusal happens before any brief, so no dispatch goes
out carrying words attributed to her that are not hers.
An entry recorded as the coordinator's own direction
(`Authority: none — main's own direction`, no quote)
renders with that fact labelled on the brief's face; a
quote is never manufactured for it.

`gameright status dispatch-check` verifies the whole
store in the same shape: every entry's grammar, every
quote's resolution, and the gates half — each gate an
entry names is compared with the approval-gates
registry (resolved exactly as gates-check resolves it).
The named classes:

- **malformed** — the entry is missing its title,
  Authority, Target, Date, or Scope section, carries a
  date that is not YYYY-MM-DD, carries a quote under an
  authority of none, names a gate in a state word
  outside the registry's vocabulary, or shares its name
  with another entry;
- **missing-quote** — a citation stands and no quote
  does;
- **uncited-quote** — a quote stands and its citation
  is not one of the resolvable forms;
- **unresolvable-citation** — an authority that is
  neither a resolvable citation nor the own-direction
  record, with no quote to judge;
- **unresolved-quote** — the cited source does not
  carry the quote character for character;
- **gate-unknown** — the entry names a gate the
  registry does not carry;
- **gate-state-conflict** — the entry claims a gate
  stood RELEASED and the registry reads it otherwise:
  the entry asserts a release the record does not hold.
  (A gate the entry recorded WAITING that the registry
  has since released is a **note**, `gate-released-since`
  — the ordinary order of events, named so the entry is
  not mistaken for stale.)

A store or source that cannot be read makes the run
**unverified**, never a pass — the family's rule. A
store directory carrying its declaration (a README
naming it the dispatch store) and no entries yet is
**sound at zero**, and the run says plainly that no
entry was verified: the store's honest birth state,
stated rather than passed over. An empty directory
without the declaration is defective — format drift,
not a pass. One honest limit, named: the check
verifies the store side only. That a sent dispatch
matches its entry is not mechanically compared — the
sent side lives in the coordinator runtime's own
submission records, which no status-family check reads,
and coupling the harness to that store is refused; the
gate that stands is the render's: no brief exists
without a resolving entry behind it.

Both runs read only — the brief prints to output and
nothing is written, no watermark moves. Standalone,
like gates-check: the consumer is the coordinator at
dispatch time, and the verdict is a per-entry named
list rather than a report figure.
