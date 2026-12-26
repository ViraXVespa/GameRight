## What you are standing up

*The prior generation: the journal form, whose serve
stands retired (GR #2024). A new setup stands up the
domain system ("Two generations" above); this walk
stands as the journal form's record.*

Three pieces, all on your machine:

- **A journal** — an append-only, hash-chained log your
  Muse reports movement into: work started, work
  finished, each with the worker's own line about it.
- **An endpoint** — a small server that takes those
  reports in, stamps who sent them, and serves the
  journal back.
- **A page** — the endpoint's own page, rendering the
  chain: who is working, on what, and what moved last.

Everything below is one command per piece, in order.
