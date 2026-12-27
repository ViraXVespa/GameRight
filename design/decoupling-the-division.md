# The division of labor

Status: current plan  
Read when: what CI judges on a pull request, what the merge act performs, and what neither may do

The Author's (2026-12-26 18:57 CST), verbatim: "CI makes sure it conforms to the merge (has all the required pieces), then the act of the merge does (only) the necessary generation."

## CI — the conformance gate

CI makes sure the PR conforms to the merge: it has all the required pieces, in their forms — the unnumbered changelog entry present, the baselines' claims present and well-formed, the sources green under the checks that judge sources — and the work itself proved to the standard the prove system sets ([prove-selection.md](prove-selection.md)). CI generates nothing: no number is assigned, no chain is folded, no surface is rendered for the PR's sake, and no verdict on a PR reads main's generated state. A check that needs a generated surface derives what it needs from the sources standing in the tree, or stands down to the landing act's signal.

## The merge act — the generation, and only the generation

The act of the merge performs the generation: it assigns the changelog's numbers in landing order, chains the baselines' claims from main's standing head and materializes the baseline files, and earns the fingerprints on the merged tree. The "(only)" is load-bearing: no re-verification marathon rides the merge, and no extra ceremony. The act allocates, chains, earns — and stops. Its failure is a signal on main, never a silence (the freeze-pull-generate decision's own term).

The renders are not the merge act's work at all. A render is a derived view of the sources; the landed sources render at the Pages publish, and a reader who needs one sooner renders from the sources on demand. Nothing rendered rides the merge, no pusher stands behind it, and no verdict waits on a committed copy.

## What this discharges — a derivation, labelled

The desk's derivation from this division, stated as a derivation and not as the Author's words: branch protection's strict (up-to-date) requirement is the coupling's enforcement arm — it exists to keep in-branch derivations honest against a moving base. Under this division nothing in a PR is judged against main's generated state, so a conformance gate has no work for the requirement to do; strict mode stands down on these repos as the decoupling lands, surface by surface, its function discharged by the form rather than relaxed by exception.

The strict-mode question was answered by the Author's reframing — asked whether strict mode stays or goes, she answered with this division. Her note (2026-12-26 18:59 CST), verbatim: "I won't always give you the answer to the questions you ask. Sometimes I will give you the answer to the question you should have asked." The derivation above is the asked question's fate, derived from her answer and recorded as derived; the question is not re-put as if unanswered.
