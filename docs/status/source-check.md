## The sources: `gameright status source-check`

The figures check faces the counts a filing claims
about its own record files; this one faces the claims
a decision document makes about the world outside
the tree — and both of its type cases were caught by
hand, in review, after the document was written: a
cost ledger's file count of 768 that a re-read under
its stated method corrected to 1,515, and a candidate
name's .com reported clear on a DNS-delegation read
where an RDAP read showed the domain registered. The
delegation read and the registration read answer
different questions; the check's discipline is to
spend each claim's own read, never a neighbouring
one (issue #1042).

The run is handed its claims directly — `--claims
PATH`, one claim per line in its class's stated
form, and no config is loaded:

```
gameright status source-check --claims decision-claims.txt --document decision.md
```

Free-text extraction from the document's prose is
not the check's act: the checkable claims are
presented in the stated forms, exactly as
figures-check's claims are handed to it. `--document`
names the decision document the claims were drawn
from; it stands in the run's provenance and is not
itself read for claims. A line in no stated
form is a **malformed claim**, named with its line —
never guessed into a claim. The classes, and the
live read that decides each:

- `pypi: package = <name>, version = <v>` — the
  package's existence on PyPI, and its current
  version when one is claimed, read from PyPI's own
  JSON record. `pypi-family: stem = <stem>, members
  = <name> ...` reads the family under a stem: each
  member must stand under the stem (the stem itself,
  or the stem followed by `-`) and exist on PyPI.
- `domain: name = <domain>, state = registered` —
  the registration state read by RDAP, the
  registration read; a DNS-delegation read is never
  spent as this one.
- `github-handle: handle = <login>, kind = user` —
  the account's existence, read from the GitHub
  account record itself, distinct from a repository
  name search; the kind, when claimed, is the
  record's own type.
- `count: value = <n>, roots = <path> ..., include
  = <glob> ..., exclude = <glob> ..., kind = files`
  — a count re-run under the method the claim itself
  states: the roots walked (a relative root reads
  against the claims file's own directory, as a
  quote's source does), the globs applied, and files
  counted, their lines summed (`kind = lines`), or
  the `match` literal's occurrences counted (`kind =
  matches`). A count claim naming no roots states no
  method.
- `quote: source = <path>, text = <span>` — the
  quotation read at its source file and compared,
  whitespace runs collapsed on both sides.

Each claim is reported at its stated strength:
**verified** (the live read carries what the claim
states), **refuted** (the live read carries
otherwise — the deciding read is named on the
claim's line), or **unverifiable**, with its reason:
no source named, no method stated, or the source
unreachable or answering in a form the check does
not spend — a refused or rate-limited read is
unverifiable, never a refutation. The state is
`verified` when every claim verified, `refuted`
when any claim stands refuted or malformed, and
`unverifiable` otherwise; a claims file that cannot
be read, or one carrying no claims at all, is
unverifiable — the check does not certify an empty
universe. The run passes only on `verified`. The
check judges no argument and repairs nothing: its
output is a per-claim stated form, not a verdict
on the document. Like figures-check it is
standalone and read-only: the live sources are
re-read fresh on every run — one read per source,
no retries — and nothing is written.
