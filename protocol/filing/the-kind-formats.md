## The kind formats

A filing carries its **kind**: the name of what the
card's act is — the work it charges, the read it
collects, the question it settles. The kinds are named
from the boards' own filings, priced on GR #2748's face
from the population the boards actually file; a filing
whose act fits no kind is a finding against this
fragment, not a filing to force into one.

Each kind has **one format**, in the demo task files'
shape (GR #2748's model specimen): the filing opens
with its `# Title`, then a **field header** — `key:
value` lines standing above the first `## ` heading —
then the kind's standard body sections under it. The
header is machine-readable without parsing prose, and
it stands in the body whatever door the filing came
through; GitHub's native issue forms validate at
submission on the web door only, so the header is the
canonical carrier and the forms, where they stand, are
its mirror (GR #2748's pricing, §4).

**Common to every kind:**

- `kind:` — the kind's name, from the set below.
- `owner:` — the desk charged: whose course the filing
  is.

Two of the specimen's fields do **not** carry over,
with their reasons:

- `status:` — a file has no native state; an issue's
  open or closed standing, its claim, and its waits
  stand in the board's own fields, labels, and links.
  A header status line would be a second, stale truth.
- `needs:` — waits stand as native blocked-by links
  under the filing-fields discipline; the header does
  not duplicate a link.

**Door and job do not ride the header either.** They
ride the door/job label family (GR #2745) — facts
needed on the face ride labels, facts that structure
the body ride the header, and the census priced no
reason to carry the fact twice: the derived index read
takes its door and job columns from the labels and the
Row line.

**The formats, per kind** — the header fields beyond
`kind:` and `owner:`, and the standard body sections
under the header:

| Kind | Header fields | Standard body sections |
| --- | --- | --- |
| work-order | `done-when:` (the Acceptance head's first line, carried up for the at-a-glance read); `units:` where the work decomposes (optional); `design:` where a design document carries it (optional) | The ground (present state, evidence's addresses) · The build (scope in both directions) · `## Acceptance` |
| bug | `repro:` (the reproduction — the steps, or the standing read that shows it; `standing` where it reproduces by standing); `expected:`; `actual:` | The defect (ground, evidence) · The reproduction in full · `## Acceptance` (the repro read after the cure, in its form) |
| audit | `scope:` (what is read); `bound:` (the read-only bound, stated — collection only; the relic exception named where it stands); `question:` (the question the collection answers) | The ground · The collection's form · `## Acceptance` (the collection standing whole at its address) |
| census | `population:` (what is counted); `classes:` (the disposition classes it will name); `scope:` where a bound stands | The ground · The counting form · `## Acceptance` (every member dispositioned, the record standing at its address) |
| pricing | `subject:` (what is priced); `question:` (the decision the price informs) | The ground · What the price reads · `## Acceptance` (the price stands on the face, with its disposition) |
| design-question | `question:`; `settles-in:` (the design document(s) the settlement lands in) | The question's ground · The priced alternatives, where they stand · `## Acceptance` (the documents carry it, landed by PR) |
| parent | `closes:` (the closing condition in words — the Author's word; the terrain's dissolution; `on-read` for the ledger rider); `population:` (the membership's form) | The charter · The population and its grouping · `## Acceptance` (the closing condition stated checkably) |
| specimen | `question:`; `reads:` (what will be read, and where its record stands); `bounds:` (the specimen's bounds — planted, bounded, self-cleaning, as they stand) | The specimen's design · `## Acceptance` (the run read back, its record standing) |

**The kinds, in one line each:**

- **work-order** — build, cure, restate, or land a
  named thing; the act ends at a landing read against
  its Acceptance.
- **bug** — a defect stands: what happens, what should
  happen, how it is shown; the act ends at the cure
  proved against the reproduction.
- **audit** — read-only collection on a question;
  collection only, the relic exception standing where
  it stands; the act ends at the collection standing
  at its address.
- **census** — a named population counted whole, every
  member dispositioned; the act ends at the census
  record. A census counts a population; an audit
  collects on a question.
- **pricing** — a thing priced before any build is
  charged; the act ends at the price standing on the
  face, with its disposition (build, finding, no-build).
- **design-question** — a question settled in the
  design documents; the act is a settlement landing in
  the documents, no machinery ahead of it.
- **parent** — an organization home or standing
  commission carrying a population as sub-issues;
  closes only on the Author's word, or on the
  terrain's dissolution — never in the ordinary course.
- **specimen** — a designed experiment run and read
  back; the act is the run and its read, not a build.

**Two riders, not kinds:**

- **The ledger** rides **parent**'s format, its
  closing condition stated as `closes: on-read` — a
  ledger is a home whose population is records, not
  cards, and the parent header carries it without a
  kind of its own for a population of one.
- **Verification** is a disposition, not a kind: the
  filer files a work order or a bug, and a later census
  assigns the disposition on the card, as the
  close-on-verification pass did. It has no format of
  its own.

**Declarations are not filed at all.** A design
declaration from the Author travels the declaration
lane (GR #2749) — straight to the design documents,
with a load-graph read and a changelog entry — and
never takes a kind, a header, or a card. A filing
whose whole act is carrying her word into the
documents, with no machinery or build standing behind
it, is a declaration that took the wrong road.

**The header and the label are read as a pair.** The
reconciler's kind axis reads the header's `kind:` line
and the `kind:` label as one fact (its defect names
stand in the practice walk's defect forms): the pair
agreeing is the filing's kind standing twice, once for
the body's reader and once for the board's; a pair
disagreeing is a form defect, and the header's
`done-when:` is likewise read against the Acceptance
head's first line it carries up — the head is the
checked form, the header line its short form.
