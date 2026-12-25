## Green, unmergeable: main moved

A settled-green PR standing `conflicting` fires its own named
transition, as a second event record:

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "green", "mergeable": "conflicting",
 "transition": "green-unmergeable",
 "title": "green, unmergeable: main moved",
 "remedy": "the reconciler merges the base branch in, re-derives what conflicts at landing, pushes, and lets a fresh CI round settle on the reconciled head",
 "destination": "main-desk", "source": "webhook",
 "fired_at": "2026-12-14T…Z"}
```

It fires when the pair completes — the green verdict and the
conflicting fact, whichever lands second — and at most once per head:
a conflicting fact re-read for the same head fires nothing, and a new
head is a new condition. It is distinct from the red event and from
the zero-CI-runs conflict heuristic (which cannot see this case at
all: CI ran, and passed).

**The transition is a trigger, not a flag.** The system reconciles
the PR itself — `gameright watch reconcile-act --repo OWNER/REPO
--pr 42 --checkout DIR --pr-read FILE` performs the act over a
checkout of the PR's branch:

1. merge the base branch in;
2. re-derive the baselines at landing — the merge takes baseline
   conflicts by unioning both sides' banked entries (every entry's
   raise record survives), then each baseline's owning check re-saves
   it over the merged tree with `--landing-with` naming the incoming
   side, so the recomputation is judged against the union of the two
   landings' recorded claims;
3. correct a claimed changelog label the chain has taken — the
   corrections are read from the landing step's own plan
   (`doc changelog land`'s machinery) against the live chain;
4. regenerate the registry surfaces when the merge conflicts on
   them — `generated/catalog.md` and `generated/mcp_tools.json`
   are derived from the registry, so a conflict in them is
   resolved by regenerating them from the merged tree's own code,
   never by hand-merging generated text; a regeneration the
   tree's generator refuses flags the conflict as a valid issue;
5. reconcile the code map, when the merge conflicts on it — the
   two sides' rows are unioned where their text outside the ticks
   agrees, and `doc code-map sync` re-derives the ticks over the
   merged tree (issue #734); what the sync leaves standing is
   named on the record, and a union the rows' prose cannot
   support is a content conflict, flagged like any other;
6. re-emit the shot protocol artifact (issue #737) — the
   godot-shot package's generated artifact is derived content,
   so a merge conflict on it is taken by neither side, and on
   every act the artifact is re-emitted over the merged tree by
   the tree's own generator (a subprocess with the tree's source
   dirs on PYTHONPATH: the installed gameright renders only its
   own protocol), emitted twice and verified idempotent, then
   read clean by the tree's own check; a generator that cannot
   emit or settle is flagged like any other valid issue;
7. assemble the growth ledger's records, where the repo
   declares one (issue #760) — a conflict on
   `design/baseline-growth.json` with both sides standing is
   taken by the union of its records, the ledger being
   append-only; then, after the re-derivation, the act runs
   `prove baselines --assemble-ledger` against the merge
   base the landing was taken at, appending the record for
   every upward move no standing record names — the derived
   half read off the base and the landed tree, the authored
   half off the raise records standing on the landed
   entries. A move with no authored half to assemble from
   flags `baseline-beyond-growth` and pushes nothing; a
   repo carrying no ledger owes nothing;
8. push, and let CI re-settle on the reconciled head;
9. record the act on the PR — the merge-in, what was re-derived,
   corrected, regenerated, re-synced, re-emitted or
   assembled, the new head — and emit a `reconciled` event
   record.

The registry surfaces' place in this act is the standing rule
for derived content (issue #731): programmatically determined
content carries no decisions, so it pays no adjudication — no
gate taxes a PR for its committed copies' freshness, and no
landing hand-merges them. The auto-render regenerates them on
the landed tree after every landing, and this act regenerates
them when a merge conflicts on them; the checks verify the
regeneration is clean and idempotent on the landed tree instead.

The routine main-moved case never reaches a human. The endpoint
(`watch serve`) still never grows hands: it detects and records;
the act is the desk-run command the transition triggers, the same
shape as the `reconcile` fallback.
