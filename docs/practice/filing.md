# The filing — reporting an issue in the board's form

Part of [practice.md](../practice.md). This page is the
worked walk; the form's definition stands in
[filing.md](../../protocol/filing.md) and its family —
the filing act, the Acceptance head, the comment form,
the kind formats, the fields — and is not restated
here. Where the walk and
the definition diverge, the divergence is a finding, not
a choice in the text; one stands named at this page's
end.

## What the act is

An issue is the board's task interface: present state,
done-when, pointers. It is never the information store —
substance lives in the design documentation, and the
issue points at it. A filing is complete in the filing
act: it leaves its desk's hand with its whole board state
set, and nothing about its state is cured later. A filing
that needs a later sweep to become readable was not
finished when it was filed.

## The steps, in order

1. **Investigate first, where the facts are not in
   hand.** The investigation runs under the read-only
   protocol: nothing written, edited, fixed, or commented;
   primary records only — the live board, the actual file
   or code, the served state, the original record, never
   a summary, a relay, or a report. The filing carries
   the reads: every fact it asserts carries its evidence,
   with exact addresses, and anything not read is marked
   unread in the filing, never smoothed over.
2. **Write the body: the header first, then the
   present state and the ground.** The body opens with
   its kind's field header — `key: value` lines above
   the first `## ` heading, in the form
   [the-kind-formats.md](../../protocol/filing/the-kind-formats.md)
   states: `kind:` and `owner:` on every filing, plus
   the kind's own fields — a work order's `done-when:`
   carried up from the Acceptance head's first line, a
   bug's `repro:` / `expected:` / `actual:`, an audit's
   `scope:` and `bound:`, and the rest per kind. Under
   the header, the ground: what stands, what is wrong
   or missing, and the evidence's addresses, in the
   kind's standard sections. Quote the words a filing
   rests on verbatim; a filing filed from a gloss files
   the gloss.
3. **State the build or the ask.** What the work is, its
   scope in both directions — what it covers and what it
   expressly does not — and, where a design carries it,
   the design's address.
4. **Carry the Acceptance head.** A required
   `## Acceptance` head in the body: a checkable
   completion statement — an equality a reader can
   verify, or an act whose standing can be read. A
   sentiment is not an acceptance; a head that would pass
   anyway states nothing. The head is checked at birth by
   the reconciler family; a filing without one is an
   unfinished filing.
5. **Derive the address from the terrain.** The body's
   derivation record names its door in the routes map's
   terms — `Row (predicted): <row>`, or `Row: none —
   door:<name>`, or `Row: none — <reason>` — carried on
   the face as the `Row:` line. **The address derives
   from the code the build will touch, read against
   `design/routes.yaml`; the subject only names the
   card.** Two builds that write one module carry the one
   address of that module's terrain, however their
   subjects differ.
6. **Set the fields in the same act.** Exactly one
   priority label, from the board's standing set; its
   `task:` family label; its milestone, in the native
   milestone field, fitted by the milestone's charter —
   never force-fit, since an uncovered card is a named
   map gap, not a filing failure to hide. A body of work
   with parts stands as sub-issue membership under its
   parent in the same act, never as a list of numbers in
   a body. Where work stands that depends on the filing,
   its `Dependents:` field is declared on the face.
7. **Set the waits in the same act.** A wait on another
   issue stands as a native blocked-by link; a wait on a
   non-issue bar is named on the face with its wait label
   (`blocked`, `needs-design-decision`,
   `awaiting-verdict`, `waiting-external`). The act
   stands in
   [waits-and-blocked-by.md](waits-and-blocked-by.md).
8. **State the staging on the face.** Where the filing
   stands in its body's order, and what it waits on —
   so the board's state reads from the filing itself,
   with no side record.

## A specimen

GR #2714 — this course's own card — read whole: its body
carries the commission quoted verbatim, the inventory it
charges as its first act, the build's shape, and an
`## Acceptance` head whose clauses a reader can check one
by one; its labels carry exactly one priority
(`priority:high`) and its task family (`task:doc`); its
milestone stands in the native field (P1: The harness);
its `Row:` line closes the body. A filing a new surface
can pick up cold and work without asking what anything on
it means.

## Defect forms

Each is flagged by the board-state reconciler by form
(the flag set stands in
[filing-prose-substitutes.md](../../protocol/filing-prose-substitutes.md)):

- **The prose substitute.** A state stated in prose
  where a field or a link carries it: a `blocked` label
  standing with the native links empty and no bar named
  (`blocked-unnamed`); a family named in a body with no
  sub-issue membership — its members stand ungrouped
  until the membership is made; a milestone carried as a
  label with the field empty — the field is what the
  reconciler reads, and the label supplies nothing it can
  read.
- **The missing Acceptance head** (`filing-no-acceptance`):
  an open filing past the grace window whose body carries
  no head, or an empty one. The filing act is not
  complete until the head stands.
- **The kind defects.** The reconciler's kind axis
  reads the header's `kind:` line and the `kind:` label
  as a pair (the formats stand in
  [the-kind-formats.md](../../protocol/filing/the-kind-formats.md)):
  `filing-no-kind` — neither the header line nor the
  label stands, past grace; `filing-kind-mismatch` —
  the pair disagree, or the header's `done-when:`
  differs from the Acceptance head's first line it
  carries up. Per kind, a missing or empty load-bearing
  field is the same class of defect:
  `filing-no-done-when` (work-order),
  `filing-bug-no-repro` (bug — any of repro, expected,
  actual missing), `filing-audit-no-bound` (audit),
  `filing-census-no-population` (census),
  `filing-pricing-no-question` (pricing),
  `filing-design-no-home` (design-question),
  `filing-parent-no-close` (parent),
  `filing-specimen-no-reads` (specimen).
- **The untriaged filing** (`untriaged-filing`): an open
  filing past the grace window carrying no triage state
  at all — no label of any kind and no native link.
- **The address derived from the subject.** Two builds
  that write one module filed under two addresses
  because their subjects differ: the shared address is
  what serializes them, and the subject-derived address
  certifies collisions as separate work (GR #2179 and
  GR #2180, 2026-12-27 — two subjects, one consumer
  module, one terrain).
- **The filing from a gloss.** A filing whose evidence is
  a summary's or a relay's wording is defective on its
  face, of the same class as a Gather that weighs: it
  files the gloss, and every later reader works from the
  gloss.

## A named divergence, standing as a finding

`protocol/filing/the-filing-act.md` requires a filing's
"door and job labels, from the board's standing label
families". The board's standing label set carries no
door or job label family — its families are `priority:*`,
`task:*`, `severity:*`, `verify:*`, `pillar:*`, the
posture labels, the wait labels, and `claimed` — and the
claim command's manual states the standing form outright:
a `task:*` label is grouping, not a door, and the door is
keyed from the body's derivation record. This walk
therefore states the label set as it stands in practice
(step 6), and the divergence stands priced on GR #2714's
face as a finding: the clause's cure is a protocol act of
its own, not this walk's silent choice.
