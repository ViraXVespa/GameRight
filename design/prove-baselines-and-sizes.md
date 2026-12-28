# Baselines and sizes

Status: current plan  
Read when: the size baselines' design — the records, the claim form, the size checks, and the component tier

Sizes are the tree's standing debt made legible: a file over its cap, a document over its limit, a component over its budget. The baseline is the record that declares the debt — what stands over, by how much, and on what ground — so that growth is a decision on record, never an accumulation nobody chose.

## The records

A baseline is an append-only chain of records under `state/baseline-records/`. A record states a raise, a cure, or a resolution, each naming its ground (the issue that authorised it). Records are never edited or taken by sides: when two chains fork, the cure is a resolution record that chains both heads, record by record — taking either side whole silently drops the other side's records and manufactures the next failure.

## The claim form

A branch does not write chained records. A change that grows a measured surface carries **claims** — records in claim form, unchained, stating the growth the change intends. Chaining is allocated at the serializing point: the landing derivation chains the claims onto the standing chain in landing order, and the materialized baseline is a render of the chain, produced on the merged tree. A fork therefore cannot be written by two branches growing the same surface at once: neither branch holds a chain to fork. The PR-side check judges the claims' form; the chain's verdict is a landing-act signal on main.

## The checks

- **File-cap** (`gameright prove file-cap`): code files against their caps, by file type. The caps exist so an agent can always read a file whole; they are a floor to work down toward, not a ceiling to renegotiate.
- **Docs-size** (`gameright prove docs-size`): documents against the tree's declared limit, design documents included.
- **The tracked-file universe**: both checks judge the same declared universe of tracked files, so a file cannot escape one check by standing outside the other's read.
- **Surface gating**: a baseline's records may gate by surface — a raise authorised for one surface does not cover another's growth.

## The component tier

Above the file sits the component: a subsystem's total mass against its budget. A component rise composed entirely of growth already authorised in sibling claims needs no second authorisation — the coverage rule reads the standing claims and excuses exactly the covered part; a rise any part uncovered refuses, naming only the uncovered moves. The tier exists so that a subsystem's total is a judged figure, not the sum of files nobody added up.

## The ratchet's doctrine

When a file outgrows its cap the answer is to cut the file, never to raise the number or the baseline behind it. A raise is a recorded exception with an authorising ground; a split performed to satisfy the cap without a value read is the ratchet running backwards, and the cap-hit on a file is the trigger for a value review before any split.

## When docs-size trips on grown docs

When `docs-size` reports growth on baselined debt, or a doc standing over its tier that the baseline never recorded, the growth is dealt with in the change that meets it, one of two ways. The first is to slim the doc down: split it into a facade that keeps its original path, so inbound links hold, plus sibling subpages divided by concern, every resulting file under its tier budget, with the text moved word for word and the new siblings routed and indexed. The second is to reassess the baseline explicitly: bank the growth as a recorded raise with its reason and authorising issue, where the growth earned its size. Either way the outcome is recorded; undeclared growth is never left to accumulate on main, where it turns every later docs change red.
