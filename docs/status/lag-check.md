## Continuity lag stamps: `gameright status lag-check`

The house's hand-kept surfaces — the memory and
continuity class the coordination project's code map
labels hand-kept — drift silently: nothing names when
one was last reconciled against its source. The lag
stamp (the programme's design §4) is the surface's own
answer, one machine-readable line:

```
<!-- lag-stamp: reconciled 2026-12-13T18:00:00Z against the live board; bound 2d -->
```

The stamp names when the surface was last reconciled,
against what source, and the freshness bound the
surface declares for itself (`<N>` minutes, hours or
days). `gameright status lag-check --surface PATH`
(repeatable — the caller names the surfaces; the stamp
duty itself is declared per surface in the
coordination project's code map) reads each one and
reports its stamp's age against its own declared
bound: **fresh**, or the defects **stale** (past the
bound), **unstamped** (no stamp line stands) and
**malformed-stamp** (a stamp line that does not parse,
two stamp lines, or an instant in the future). A
surface that cannot be read is **unverified**, never
fresh, and a run naming no surface is a plain-words
refusal — a lag check over nothing would be a vacuous
pass. The run reads only and fails on any state but
sound.
