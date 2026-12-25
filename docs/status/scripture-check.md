## The ruling records: `gameright status scripture-check`

The house's ruling records — the approval-gates
registry, the open-decisions register, and
`MEMORY.md`'s ruling sections — lead with the Author's
verbatim sentences, each carrying its citation.
gates-check verifies the registry's shape and
decisions-check verifies that a Decided entry's
citation resolves; neither reads the quoted sentence
against the source it cites. That comparison was the
2026-12-14 scripture repair's work, done by hand over
104 records, and the defect class re-enters with every
new record written. This check is that comparison,
mechanized (issue #675). The corpus is the house's
ruling records only, per the Author's scope split: the
theoviralogy corpus is the Holy Office's, and this
tool neither runs over it nor cites it as an
acceptance case.

Each surface is parsed in its own grammar — a gates
surface's `## G-N · title` entries and its
removed-gates entries, a decisions surface's `##
Decided` entries (a section heading's date is the
fallback citation for an entry carrying none), a
memory surface's top-level bullets. Every quoted span
is paired with the citation its record carries: a
file citation (`file:~/memory/….md`, a
`memory/<date>.md#L<line>` path) resolves to that
file — against the citing surface's tree, then the
`--sources` roots, then the home directory — and a
date citation resolves to that date's daily note,
`memory/<date>.md`. The test is exact presence: the
only normalization is whitespace layout, applied to
both sides alike, because hand-kept markdown wraps a
quote across lines. Every wording character, every
punctuation mark, every transmission mark must match
as written, so no normalization can launder a cut
quote into a match.

The reports are mechanical **candidates**, never
verdicts:

- **not-found** — the span does not stand in the
  source it cites, or stands far from the line its
  citation names: a candidate misquote, or a
  candidate wrong citation.
- **truncated** — the span stands in the source as
  only part of the source's quoted sentence; the
  check prints what the source carries beyond the
  span, after it or before it. A span standing
  unquoted in its source is verified on presence
  alone — with no quoted sentence to compare against,
  the check claims no truncation.
- **gloss-only** — a ruling record carrying no cited
  quoted span at all. A record that declares itself
  on its face (`house gloss only`, `no verbatim
  preserved` — the repair's own honest mark) is named
  as **declared**, not counted a candidate.
- **unresolved-source** — the cited source could not
  be read, so the span cannot be verified against it;
  named with its path, never passed over.

Whether a gloss's word is load-bearing, and whether
two rulings were fused into one record, stay agentic
judgements — the check emits the verbatim-fidelity
candidates those judgements start from, and claims
nothing about them. The state is `sound` when no
candidate stands, `defective` when any does, and
`unverified` when a surface could not be read — never
an empty pass over a surface the run did not read.

The surfaces resolve in order: `--surface PATH`
(repeatable) names them directly and the config is
not loaded at all (the gates-check rule); otherwise
the gates registry (the `gates:` path, or `gates.md`
at the root), the decisions register (the
`decisions:` path, or `open-decisions.md` at the
root), and `MEMORY.md` at the home directory. The run
reads only and fails on any state but sound.
