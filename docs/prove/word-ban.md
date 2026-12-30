## Banned words in hand text: `gameright prove word-ban`

A banned word family is a ruling about text, and text is
where it recurs: a scrub sweeps once, and the word lives on
in the surrounding prose new work copies, so it re-enters
until something stands watch. `word-ban` (issue #1900) is
that watch — a census of the tree's hand text against the
banned classes the tree declares, in the same class form
`message-scan` carries for commit messages.

The classes stand in `design/word-ban.toml`:

```toml
excludes = ["state/baseline-records/*", "CHANGELOG.md"]

[[class]]
name = "the banned word family"
needles = [["den", "ominat"]]
reports = ["packages/*/tests/*"]
reason = "the house's banned accounting word — say named, stated, or recorded instead."
```

A needle is a literal, or a list of fragments joined at
load, so a public tree carries a class without the literal
ever standing in it. The census reads the tree's hand text
whole — a file that does not decode as UTF-8 is not text
and is counted as skipped — and judges it in three
terrains, stated on the check's own face:

- **Judged** text fails on an occurrence. A class with no
  `judges` patterns judges every in-scope path outside its
  reported ground; with patterns, only the paths they name.
- **Reported** ground (a class's `reports`) is terrain a
  standing card owns: censused and printed under that
  ground, never failing here — this tree reports the
  packages' tests alone, GR #1841's census ground, whose
  fixtures carry the family's words as specimens under
  test. Every other surface is judged, the signal manual
  included.
- **Excluded** ground (the config's `excludes`) is never
  read: banked baseline records (data the derivation
  banks, not prose — a hand cure would falsify them),
  shipped changelog history, benchmark records and subject
  trees, and generated surfaces, which are derived content
  judged at their sources.

The standalone command serves the verdict form
(issue #2725): a pass serves the verdict and its counts —
the reported ground's census carried as its count, its
hit lines behind `--all`, which serves the whole census
byte-identical to the standing body — and a failure
serves its hit lines whole, the exception a failure
carries. Under the umbrella the check's own record
stands as it composes it.

A class may carry a `reason` — why it stands on the list,
in plain words, for whoever finds the list — and a failure
prints the failing classes' reasons beside the verdict, so
the writer reads what to say instead at the moment it costs
them. A hit names its class and its file only — never the string,
never the carrying line — and the refused strings are never
written literally in the check, its tests, these docs, or
its output. A tree declaring no classes stands INFO, never
a vacuous pass, and a malformed config refuses in plain
words and judges nothing. Under the umbrella the check is
selected by any non-empty change set: it censuses the
standing text, not the diff, because any change can carry
a banned word in.
