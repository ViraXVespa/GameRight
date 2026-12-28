# Filing — the board's filing form

An issue is the board's task interface: present state,
done-when, pointers. It is never the information store —
substance lives in the design documentation, and the issue
points at it. This manual states the form a filing takes so
that a machine can read the board's state from the entries
themselves: the card states the present, the domain record
appends the past, and comments are neither — discussion and
witness, never state. The native-fields discipline (plan
step 80) and the Acceptance head at birth (step 81) complete
against this document; the desks adopt the form on their
boards as it lands. The claim grammar the filing later
moves under stands in [status.md](../docs/status.md); the
reconciler that judges the form stands in
[signal.md](../design/signal.md).

One word family is banned outright in anything written for
this board: the list stands in
[word-ban.toml](../design/word-ban.toml), in fragments with
its reasons, and `gameright prove word-ban` checks the tree
against it.

See [filing-fields.md](filing-fields.md) for families, waits, grouping, posture, and severity/priority, and [filing-prose-substitutes.md](filing-prose-substitutes.md) for flagged prose substitutes.

## Investigating before a filing

A filing's facts are not always in hand when the
need for it is. When a thing needs immediate
investigation so an issue can be filed accurately,
the investigation runs under the **read-only
protocol** (the Author's word, 2026-12-19) — this
form's investigation clause, a filing requirement
beside the form's standing clauses:

- **Read-only.** During the protocol nothing is
  written, edited, fixed, or commented; the
  investigation ends at the filing, or at the
  finding that no issue stands.
- **Primary records only.** The reads are the live
  board read, the actual file or code, the served
  state, the original conversation record — never
  a summary, a relay, a desk's report, or memory.
- **The filing carries the reads.** Every fact the
  filing asserts carries its evidence: verbatim
  quotes and live-read times, with exact addresses
  (issue numbers, paths, journal seqs). Anything
  not read is marked unread in the filing, never
  smoothed over.

A filing whose evidence is a summary's or a
relay's wording is defective on its face, of the
same class as a Gather that weighs: an issue
filed from a gloss files the gloss.

## The filing act

A filing leaves its desk's hand with its board state set in
the same act — nothing about its state is cured later:

- a **priority label**, from the board's standing set;
- its **grouping**, in the native fields below (milestone,
  family, waits);
- its **staging stated on the face** — where it stands in
  its body's order, and what it waits on, in the forms
  below;
- its **declared dependents**, where work stands that
  depends on it: a `Dependents:` field on the face, in
  the conventions field grammar
  (`Dependents: #1461, #1514`) — the declaration the
  reconciler reads against the native blocked-by
  links, whose `dependents-unwired` flag (GR #1517)
  stands in [signal.md](../design/signal.md) beside the
  reconciler's other flags;
- a **`## Acceptance` head** in the body (its own section
  below);
- the body's **derivation record** naming its door in the
  carried map's terms — the record the claim gate and the
  status door's axis read (`Row (predicted): <row>`, or
  `Row: none — door:<name>`, or `Row: none — <reason>` for
  an exception class). A record naming a door the routes do
  not declare is a miss, whoever carries it. **The address
  derives from the terrain: the code the build will touch,
  read against the routes map — the subject only names the
  card.** Two builds that write one module carry the one
  address of that module's terrain, however their subjects
  differ, and the shared address is what serializes them:
  an address derived from what a card is about will keep
  certifying collisions as separate work (GR #2179 and
  GR #2180, 2026-12-27 — two subjects, one consumer module,
  one terrain).
- its **door and job labels**, from the board's standing
  label families — the labels naming the card's door and
  its job within it, the axis triage reads the board by.
  A card missing its priority, door, or job label is a
  **triage failure** by definition (the Author's
  standard, 2026-12-27), cured at filing, never left
  standing for a later sweep.

## The Acceptance head

A filing carries its done-when as a required
**`## Acceptance`** head in the body: a checkable
completion statement — an equality a reader can verify, or
an act whose standing can be read — in the form GR #1365
exemplifies (the page's header number equals the journal's
live open set at that instant, verified by an independent
read in the act). A sentiment is not an acceptance; a head
that would pass anyway states nothing.

The head is **checked at birth, by the same family that
checks the rest of the filing form** — the reconciler
family above, whose flag for it is `filing-no-acceptance`
(GR #1413): an open filing past the grace window with no
head in its body, or an empty one, draws the flag in the
signal journal, and the flag clears when the head stands.
An issue filed without one is an unfinished
filing, returned the way a landing without a successor is
returned: the filing act is not complete until the head
stands. At landing, the landing record cites the head or
the landing is incomplete — the head is the statement the
landing is read against.

This head is the filing's own instrument. The starter
template's `## Acceptance` head in a project's
`design/overview.md` is a project-purpose statement, a
different instrument that happens to share the name;
neither judges the other.
