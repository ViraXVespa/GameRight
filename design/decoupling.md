# Decoupling — generation at the merge

Status: current plan  
Read when: why a pull request carries no generated global state, where generated surfaces are produced, and what a landing may and may not pay for — the generated-surfaces architecture  
Code: `packages/gameright-core/src/gameright/core/generate/` and kin (code-map: `generation`)

A pull request carries its work and nothing else. Every generated global surface — the changelog's numbers, the baselines' chains and materialized files, the registry's renders, the code-map, the roadmap, the showcase, the fingerprints — is produced where its order exists, never in-branch against a moving base: the allocations at the merge onto main, in landing order; the renders at the Pages publish, derived from the landed sources. Main moving under a PR is therefore a non-issue in the normal case; the only coupling that remains is a genuine conflict on the same source lines, which is work, not churn.

## The doctrine

The Author's, stated first on the changelog and then whole (2026-12-26):

- "The merge increments the changelist numbering in whatever order the PR lands on main..." (18:51 CST)
- "That's how all of the generative processes should work." (18:52 CST)

Every generative process allocates and renders at the serializing point — the merge onto main, in landing order — never in-branch against a moving base. A surface couples a PR to main only because its PR carries an allocated or rendered global state whose correctness is judged against current main, so every move of main re-opens it. The doctrine moves the allocation and the render to the one moment main is not moving relative to the act: the landing itself. For the renders, the landing's settled carriage is the publish: a render is a view of the sources, the Pages publish is where the landed tree is read whole, and no act pushes a render back to main. This is her priority consideration 4 — the generative process invisible, fast, seamless — stated as its design law: nothing generated in-branch, nothing re-derived against a base that moved, nothing for a seat to re-bank by hand.

A surface that cannot take this form names why, specifically — a named structural reason, priced — never an exception by habit. The one named exception stands in [decoupling-the-surfaces.md](decoupling-the-surfaces.md): the workflows.

## Core invariants

- **A PR carries its work.** Sources, the unnumbered changelog entry, the baselines' unchained claims — the pieces, in their forms. No allocated number, no chain head, no rendered global file rides in-branch.
- **The merge is the serializing point.** Allocation and rendering happen there, serially, in landing order, against the merged tree — so a collision the old form cured after the fact cannot form at all.
- **CI generates nothing.** CI is a conformance gate: the PR has all the required pieces, in their forms, and the work is green. The division stands in [decoupling-the-division.md](decoupling-the-division.md).
- **The merge act does only the generation.** It allocates, chains, earns — and stops. No re-verification marathon rides it. The renders are not its work.
- **The sources are the truth; a render is a view.** No reader — tooling or human — is owed a committed copy of a render. Tooling reads pull the published render, or render from the sources on demand; where the committed files stood, the tree carries the sources and a pointer to the published render. The Author's correction that settled the carriage (2026-12-26 21:03 CST), verbatim: "Why can't they ride it? Who said they have to be repo pages? Can't tooling reads pull from wherever the single source of truth lives?"
- **The vehicle already stands — as an ancestor.** Freeze-pull-generate ([freeze-pull-generate.md](freeze-pull-generate.md)) decided the render half: the freeze is the merge. Its carriage — a workflow committing the renders back to main — was proved once and refused at the protection boundary: a direct push cannot satisfy required status checks, and no standing pusher stands in its place (the Author, 2026-12-26 20:52 CST: "Or it's just a one time retool when needed?" — the merge-render tool stands as the on-demand render instead). The publish form above supersedes the push forms whole. This family completes the decision — the changelog's allocation folds into the merge act, and each surface takes its priced form.

## The parts, and where they live

- **The landing act** — the merge-time machinery: it allocates and chains on the merged tree. Freeze-pull-generate's decision, its ancestor, stands at [freeze-pull-generate/the-decision.md](freeze-pull-generate/the-decision.md).
- **The changelog's assignment** — `gameright core changelogland`: at landing today, but in-branch against the live base. This design moves it the last step, into the merge act ([decoupling-the-surfaces.md](decoupling-the-surfaces.md)).
- **The baselines' claims and chaining** — the baselinerecords machinery (append, fold, materialize): PRs carry claims unchained; the landing derivation chains them from main's standing head and materializes the baseline files on main.
- **The renders** — the registry surfaces from `generate/stamps.py`, the code-map from sources only, the roadmap and the showcase: produced at the Pages publish from the landed sources; in the PR, their guards judge the sources; in the tree, the sources and a pointer stand where the committed renders stood.
- **The measure** — [decoupling-the-measure.md](decoupling-the-measure.md): the end state, and the baseline figure it is re-measured against.

## Jobs

| Job | Open |
|---|---|
| The division of labor | [decoupling-the-division.md](decoupling-the-division.md) |
| The surfaces, form by form | [decoupling-the-surfaces.md](decoupling-the-surfaces.md) |
| The measure | [decoupling-the-measure.md](decoupling-the-measure.md) |
