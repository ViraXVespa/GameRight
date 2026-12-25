## The seat spans: `gameright status seat-span` and `gameright status seat-table`

The hours of a build live before its PR opens, and
for a long time nothing measured them: the board
knew a PR's eighteen minutes, not the seat's three
hours. Issue #1480's instrument is a per-seat cycle
record — one small file per seat in a store the
deployment declares under **`seat_spans:`** in
`design/status.yaml` (layered like `dispatch:`: a
profile's key wins over the top level; `--store`
bypasses the config entirely) — appended by the
seat itself at its landing, in the landing act:

```
gameright status seat-span --seat 4d3a610c --repo GameRight --issue 1480 --size small --setup-s 145 --build-s 1500 --prove-cheap-s 300 --prove-heavy-local-s 0 --ci-wait-s 600 --landing-s 240 --regates 1 --contention "sole seat under a stand-down"
```

A record carries the seat's id, repo, issue, date,
and size class (`small` or `large` — the filing's
bar is stated on small builds), the contention the
seat ran under in its own words, a re-gate count,
and the phase spans in seconds, cheap-gate time
and heavy-suite time separate by design: `setup`,
`survey`, `build`, `prove_cheap`, `prove_heavy_local`,
`ci_wait`, `landing`. The total is derived, never
stored. One record stands per seat: a second append
under the same seat id is refused — the first
writing stands, as everywhere in this house.

`gameright status seat-table` reads the store back
as the filing's phase table: one markdown row per
seat, then the medians — overall, and the
small-build median against the 1800-second bar the
issue states, with the accrual count standing on
its face (`n of 50`), so a reader can see whether
the median is a verdict or a first specimen. A
malformed record fails the read and names its
file; an absent store refuses in plain words. Over
MCP, `seat-span` classifies as a **write** and
`seat-table` as a **read**.
