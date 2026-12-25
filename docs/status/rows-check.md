## The row cache: `gameright status rows-check`

The house's triage adoption derives an issue's row from
its derivation record — the record is the source — and
desks filter boards by the `row:` labels, which are a
cache of that derivation, fixed on sight. Nothing
compared the cache against the source: a wrong slug
stood on eight DepthDriver issues through a whole
migration pass until it was corrected by hand. This
check is the comparison, made mechanical and complete.

For every open issue on a watched board, the row is
derived from the issue's derivation record and compared
with the issue's `row:` label. The record's grammar and
precedence are the derivation family's own: a record
whose first line reads `Row (predicted): <slug>`
(satellites may follow; they are not judged — the cache
holds the primary alone), or `Row: none — <reason>` for
an issue deliberately outside every row; the body's
record governs, and where the body carries none, the
first record-carrying comment in board order does. A
§3 claim comment is not a derivation record: its
`Row: <slug> — batch: …` line belongs to the claims
ledger, and this check never reads it as one.

Every mismatch is named, with the issue and the remedy:

- **disagreement** — the record and the label name
  different rows, or the record reads `Row: none` and a
  label stands anyway;
- **record-without-label** — the record names a row and
  no label stands: the cache is missing;
- **label-without-record** — a label stands and no
  record exists anywhere on the issue: a cache entry
  with no source;
- **multi-label** — two or more `row:` labels on one
  issue, a shape the family's evidence read has no rule
  for, named as its own class rather than resolved by
  an invented precedence;
- **undeclared** — the record, or a label, names a row
  the board's own `design/code-map.md` does not declare
  among its systems (the vocabulary is read from that
  board, in the same run). Cache and source agreeing on
  an undeclared row earns both findings: agreement is
  not innocence. A board whose code-map cannot be read
  keeps its agreement verdicts and names its vocabulary
  state; undeclared is not judged for it.

An issue with neither a record nor a label is outside
the triage system — counted, not named. A board that
cannot be read is **unverified**, never clean, and the
run fails on any state but clean:

```
gameright status rows-check --root ~/workspace/coordination
```

The check reads only — it never writes a label; fixing
on sight stays the desks' act, and the gate's job is to
make the sighting mechanical and complete. Standalone,
like receipts-check and gates-check: the consumers are
desks at intake and claim time and hygiene sweeps, the
verdict is a per-issue named list rather than a report
figure, and the packet's claims read already covers the
same boards for live-work purposes.
