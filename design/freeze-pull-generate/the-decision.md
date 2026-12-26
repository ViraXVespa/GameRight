# The decision

Status: record
Read when: freeze-pull-generate: the decision

Generated surfaces stop being committed artifacts whose staleness is
policed. The paradigm is freeze, pull, generate:

1. **The freeze is the merge.** A merge to main fixes the source tree.
2. **The pull is the render's own checkout** of that tree.
3. **The generate is a standing act, not a seat's errand:** a workflow
   fired by the push to main regenerates every generated surface in
   place on the merged tree and commits the result to main itself. No
   agents, no regeneration PRs. The signal system's part is the record:
   the render act and its outcome stand in the journal like any other
   movement, so a failed render is a signal, not a silence.

There is no old one to judge against. Staleness is not a state that can
exist; the only fact to check is that generation ran on this freeze.
