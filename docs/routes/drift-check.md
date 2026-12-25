## The drift check: `setup starter --check`

The lay-down's accounting is also a standing audit:

```sh
gameright setup starter --check
```

It writes nothing. It re-derives what the starter would
render for the tree's declared routes and profiles and
compares it against what stands on disk, naming each
generated route surface in plain words: **current** (it is
what the declaration renders), **drifted** (it stands but
differs — the declaration moved, the generating version
moved, or a hand edited the generated part), **missing**
(the declaration renders it and it is not there), or
**leftover** (it stands, starter-owned, but the declaration
renders no such file). Two surfaces are judged by their
generated part only: an incorporation frame by its facts
head — the owner section below the marker is the project's
own, filled in by hand — and the AGENTS.md starter section
by its route-derived lines, the router rows the declaration
renders. Placed skills are judged whole: a placement whose
bytes differ from the rendering — a newer bundled skill
behind it, or a hand edit — reads **drifted**, and a
removed profile's placements read **leftover**, found by
the claim of origin in their provenance comments and named
with the profile that placed them. A tree that declares
no routes or profiles gets the plain statement of that
fact, never a vacuous pass.

The check runs in CI from the day the tree declares routes:
`gameright setup ci` detects the declaration and gives the
tree a `routes` job that runs `gameright setup starter
--check`, beside its other generated-surface checks.
