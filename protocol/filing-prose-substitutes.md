# Filing — prose substitutes and what flags them

Part of [filing.md](filing.md).

## The prose substitutes, and what flags them

A state stated in prose where a field or a link carries it
is a defect, and the board-state reconciler
(`gameright signal board-reconcile`, GR #1140's machinery)
flags it by form. The reconciler flags; it does not assign
— which milestone, family, or door an issue belongs to
stays the desk's judgment. Its judgment shares the filing
grace window (24 hours by default): a filing inside the
window is in flight, not decay.

The label/link flags, posted on the issue's face for the
desk's cure:

- **`blocked-unnamed`** — a `blocked` label standing, the
  native links read and empty, and no bar named on the
  face: the label asserts a wait no machine can follow.
- **`spent-link`** — the native blockers all closed, but
  the face names another bar (another issue, a non-issue
  bar, another wait label): the link is spent and the
  stated bar has moved on.
- **`untriaged-filing`** — an open filing past the grace
  window carrying no triage state at all: no label of any
  kind and no native link.

The grouping flags (GR #1181's axis, narrowed to the map's
terms by #1230), carried in the signal layer's record as
`triage.flagged` events since GR #1368 — a cycle posts
nothing for them; a flag a caller names as one that must
reach a human posts once on its face, as the named
exception, and stands:

- **`grouping-no-milestone`** — an issue standing in a
  family (a sub-issue of an open umbrella, or an umbrella
  itself) carrying no milestone. Family standing is
  parentage alone; a grouping label is no evidence of it.
- **`grouping-no-door`** — a family or milestone member
  whose derivation record resolves to no door of the
  board's carried map, where its body of work resolves
  doors. The umbrella itself is exempt — it is the family.
- **`grouping-undeclared-door`** — a record naming a row
  or a door the board's map does not declare. No family
  evidence is needed; the record itself fails against the
  map, and no issue is exempt.

The filing flag (GR #1413), carried in the layer's
record on the grouping forms' precedent — a cycle posts
nothing for it; the named human exception posts it once,
as theirs:

- **`filing-no-acceptance`** — an open filing past the
  grace window whose body carries no `## Acceptance`
  head, or whose head stands empty. It clears on the run
  that reads the head standing in the body; the head is
  read in the body alone, the filing act being the body's
  act. The section below states the head it checks.

An issue draws at most one grouping flag per run, in the
order undeclared-door, no-milestone, no-door. The retired
form **`grouping-no-task`** stands named here so its
absence is a decision, not a gap: its evidence was the
label vocabulary the #1230 narrowing retired.

The three substitutes the discipline names first are the
specimens of the forms above: a `blocked` label with an
empty blocked-by list (`blocked-unnamed`), a family named
in a body with no sub-issue membership (no parentage, so
no rollup — the family's members stand ungrouped until the
membership is made), and a milestone carried as a label
with the field empty (the field is what the reconciler
reads; the label supplies nothing it can read).
