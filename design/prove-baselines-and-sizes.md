# Baselines and sizes

Status: current plan  
Read when: the size baselines' design — the records, the claim form, the size checks, the component tier, and the weekly consolidation act

Sizes are the tree's standing debt made legible: a file over its cap, a document over its limit, a component over its budget. The baseline is the record that declares the debt — what stands over, by how much, and on what ground — so that growth is a decision on record, never an accumulation nobody chose.

## The records

A baseline is an append-only chain of records under `state/baseline-records/`. A record states a raise, a cure, or a resolution, each naming its ground (the issue that authorised it). Records are never edited or taken by sides: when two chains fork, the cure is a resolution record that chains both heads, record by record — taking either side whole silently drops the other side's records and manufactures the next failure.

## The claim form

A branch does not write chained records. Growth a change intends is stated as **claims** — records in claim form, unchained. Chaining is allocated at the serializing point: the landing derivation chains the claims onto the standing chain in landing order, and the materialized baseline is a render of the chain, produced on the merged tree. A fork therefore cannot be written by two branches growing the same surface at once: neither branch holds a chain to fork. The PR-side check judges the claims' form; the chain's verdict is a landing-act signal on main. Claims are written by the weekly consolidation act (below), not carried per landing: a task's own course states its growth as measurement, and the weekly act's save writes the claims for the week's standing growth in one pass, in the banking form PR #2503 proved.

## The checks

- **File-cap** (`gameright prove file-cap`): code files against their caps, by file type. The caps exist so an agent can always read a file whole; they are a floor to work down toward, not a ceiling to renegotiate.
- **Docs-size** (`gameright prove docs-size`): documents against the tree's declared limit, design documents included.
- **The tracked-file universe**: both checks judge the same declared universe of tracked files, so a file cannot escape one check by standing outside the other's read.
- **Surface gating**: a baseline's records may gate by surface — a raise authorised for one surface does not cover another's growth.

## The component tier

Above the file sits the component: a subsystem's total mass against its budget. A component rise composed entirely of growth already authorised in sibling claims needs no second authorisation — the coverage rule reads the standing claims and excuses exactly the covered part; a rise any part uncovered refuses, naming only the uncovered moves. The tier exists so that a subsystem's total is a judged figure, not the sum of files nobody added up.

## The ratchet's doctrine

When a file outgrows its cap the answer is to cut the file, never to raise the number or the baseline behind it. A raise is a recorded exception with an authorising ground; a split performed to satisfy the cap without a value read is the ratchet running backwards, and the cap-hit on a file is the trigger for a value review before any split.

## The weekly consolidation act

The Author's design statement (2026-12-29, verbatim): "Also, it seems like size checks and stuff are a regular part of every task. The design is more for size consolidation to be like a weekly thing that also removes any wasteful/unnecessary code at the same time." Size consolidation is therefore a weekly act, not a regular part of every task. One act, on a weekly cadence, owns the consolidation of the size records and the removal of wasteful and unnecessary code, in one pass.

**Its inputs** are the tracking the restoration (GR #1942) kept: the size judges' measures and reports, running on every surface; the baselines standing as records of declared sizes; and the sweep trigger's thresholds and state. Between acts the tracking accumulates — every task's course measures and reports, and the week's growth stands visible in the judges' movement lines as the act's working list. Nothing is banked between acts, and nothing needs to be: the measures are the input, not a per-task ledger.

**Its work** is one pass over the week's standing growth, in two kinds:

- **Consolidation.** The baselines re-save in its cured form (GR #2550): bank/raise only, every figure byte-verified against the standing tree, the save pruned by record to what it banks, a save that would write a discharge claim against a standing claim refused in plain words before anything is written, and every written baseline honouring its read-back. The act's claims ride one consolidation PR in the banking form PR #2503 proved, chaining at its landing in the ordinary form. Growth that earned its size is banked as a recorded raise with its reason and authorising issue; growth that did not is not banked — it is the second kind of work.
- **Removal of wasteful and unnecessary code.** The surfaces the tracking names — a file standing over its cap, a doc standing over its tier, a component over its budget, dead or wasteful code the measures expose — are cut in the same pass, under the ratchet's doctrine: a cap-hit is first a value review, and the cure is to slim or split the surface (a doc splits into a facade that keeps its original path, so inbound links hold, plus sibling subpages divided by concern, every resulting file under its tier budget, the text moved word for word and the new siblings routed and indexed), never to raise the number to fit. Raising a cap or a limit to fit standing growth is outside the act's work, as is a split performed to satisfy a cap without a value read.

**Its record** is the act's own: the consolidation PR carries the claims it banks and the cuts it makes, and its landing record states the week's population whole — what was banked, what was cut, what stands over still and on what ground — so the baselines' chain and the act's record together are the size system's history. A discharge/standing claim conflict in the population is met by this act, as the population's owner: the act names the conflict on its record, and its settlement is a person's decision, recorded by hand inside the act, in the cured save form's own words. Until that decision stands, the conflict stands as the weekly act's named exception; it blocks no task's course, because no per-task save stands for it to refuse.

## What a task's own course carries

A task's course carries tracking and measurement, in the restoration's standing form: the size judges run and report in the task's course and in CI as measured checks; the baselines stand as records; the sweep trigger keeps its thresholds and keeps recording crossings. Enforcement stands as the restoration left it — a per-surface configuration (on for cloud and refactorer surfaces, off for local and web, per GR #1942 and PR #1982) — and this design does not move it: the weekly cadence governs consolidation and banking, not the surfaces' gate configuration.

A task whose change grows a measured surface states the growth in its record as measurement — the judges' own lines — and carries nothing further for size: no claims, no baselines save, no growth ledger on its landing report. Banking is the weekly act's home; the per-landing save and the per-flight growth ledger do not stand. A cap-hit a task meets is named in its record as tracking for the weekly act, whose value review and cut are the cure — the task does not split or raise to satisfy the cap inside its own course, except where the cap-hit blocks the task's own work, and then the cut is the task's, stated as such.
