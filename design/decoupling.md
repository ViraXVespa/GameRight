# Decoupling — generation at the merge

Status: current plan  
Read when: why a pull request carries no generated global state, where generated surfaces are produced, and what a landing may and may not pay for — the generated-surfaces architecture  
Code: `packages/gameright-core/src/gameright/core/generate/` and kin (code-map: `generation`)

A pull request carries its work and nothing else. Every generated global surface — the changelog's numbers, the baselines' chains and materialized files, the registry's renders, the code-map, the roadmap, the showcase, the fingerprints — is produced at the one point where order exists: the merge onto main, in landing order. Main moving under a PR is therefore a non-issue in the normal case; the only coupling that remains is a genuine conflict on the same source lines, which is work, not churn.

## The doctrine

The Author's, stated first on the changelog and then whole (2026-12-26):

- "The merge increments the changelist numbering in whatever order the PR lands on main..." (18:51 CST)
- "That's how all of the generative processes should work." (18:52 CST)

Every generative process allocates and renders at the serializing point — the merge onto main, in landing order — never in-branch against a moving base. A surface couples a PR to main only because its PR carries an allocated or rendered global state whose correctness is judged against current main, so every move of main re-opens it. The doctrine moves the allocation and the render to the one moment main is not moving relative to the act: the landing itself. This is her priority consideration 4 — the generative process invisible, fast, seamless — stated as its design law: nothing generated in-branch, nothing re-derived against a base that moved, nothing for a seat to re-bank by hand.

A surface that cannot take this form names why, specifically — a named structural reason, priced — never an exception by habit. The one named exception stands in [decoupling-the-surfaces.md](decoupling-the-surfaces.md): the workflows.

## Core invariants

- **A PR carries its work.** Sources, the unnumbered changelog entry, the baselines' unchained claims — the pieces, in their forms. No allocated number, no chain head, no rendered global file rides in-branch.
- **The merge is the serializing point.** Allocation and rendering happen there, serially, in landing order, against the merged tree — so a collision the old form cured after the fact cannot form at all.
- **CI generates nothing.** CI is a conformance gate: the PR has all the required pieces, in their forms, and the work is green. The division stands in [decoupling-the-division.md](decoupling-the-division.md).
- **The merge act does only the generation.** It allocates, chains, renders, earns — and stops. No re-verification marathon rides it.
- **The vehicle already stands.** Freeze-pull-generate ([freeze-pull-generate.md](freeze-pull-generate.md)) decided the render half: the freeze is the merge, and a workflow fired by the push to main regenerates the surfaces on the merged tree and commits the result to main itself. This family completes that decision — the changelog's allocation folds into the same act, and each surface takes its priced form.

## The parts, and where they live

- **The landing act** — the merge-time machinery: freeze-pull-generate's push-to-main workflow, extended to allocate and chain as well as render. Its decision stands at [freeze-pull-generate/the-decision.md](freeze-pull-generate/the-decision.md).
- **The changelog's assignment** — `gameright core changelogland`: at landing today, but in-branch against the live base. This design moves it the last step, into the merge act ([decoupling-the-surfaces.md](decoupling-the-surfaces.md)).
- **The baselines' claims and chaining** — the baselinerecords machinery (append, fold, materialize): PRs carry claims unchained; the landing derivation chains them from main's standing head and materializes the baseline files on main.
- **The renders** — the registry surfaces from `generate/stamps.py`, the code-map from sources only, the roadmap and the showcase: produced on main at the merge; in the PR, their guards judge the sources.
- **The measure** — [decoupling-the-measure.md](decoupling-the-measure.md): the end state, and the baseline figure it is re-measured against.

## Jobs

| Job | Open |
|---|---|
| The division of labor | [decoupling-the-division.md](decoupling-the-division.md) |
| The surfaces, form by form | [decoupling-the-surfaces.md](decoupling-the-surfaces.md) |
| The measure | [decoupling-the-measure.md](decoupling-the-measure.md) |
