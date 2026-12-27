# The code map and the guards

Status: current plan  
Read when: the code map's design, the bounded write batch, the drift guard, or log pruning

## The code map

`design/code-map.md` is the tree's live code map: one row per system, each row naming the system's live files. Its design:

- **A row is a claim the check can judge.** `gameright doc code-map check` diffs the map against the live files: a code file no row covers is UNMAPPED, a ticked path that does not exist is MISSING, a file in two rows is a DUPLICATE. A split system is ticked as its facade folder, an unsplit one as its file, so a split that turns `x.py` into `x/` without updating its row fails the check.
- **The map moves with the code.** When a slice splits a module, it updates the map in the same commit; the map is part of the change, not a survey taken later.
- **Every row has a join decision.** The routing table's doors declare the systems they govern; a row no door governs stands in the `doorless_systems` declaration, by deliberate decision (the root suite is this tree's standing specimen — its design record is [root-suite.md](root-suite.md)). An undecided row fails the roadmap check, and a batch packet on an undecided row refuses outright: the join is how work reaches the code, so its absence is a stop, not a gap to route around.
- **Sync is the cure, not the habit.** `gameright doc code-map sync` reconciles the map against the tree; it exists for the cases where the map and the tree were separated by something other than a change's own act, and its use is recorded like any other repair.

## The write batch

Bounded doc patches (`gameright doc patch`): a document edit is submitted as a bounded patch against a named file, applied whole or refused whole. The bound is what makes a machine edit reviewable — the patch states its extent, and an edit that cannot be bounded is a rewrite, which goes through scaffolding and review in its own form rather than arriving as an unbounded patch.

## The guards

- **The drift guard** (`gameright doc drift`): a restated fact — a number, a name, a claim repeated in a second document — is a liability the guard judges: it reads the restatements against their source and names the ones that disagree. The design's answer to drift is not "write it once" as an exhortation; it is a check that knows where the restatements stand.
- **Log pruning** (`gameright doc prune`): the tree's logs are kept to their working size by the same bounded principle — pruned by rule, with what was removed named, never silently truncated.
- **The dupes allowance**: near-duplicate documents are judged against `design/doc-dupes-allow.json`, the declared set of deliberate duplicates; a duplicate not in the allowance is named, and one in it is a decision on record, not an oversight.
