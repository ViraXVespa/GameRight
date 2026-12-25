## Verifying and merging a pull request

**verify-and-merge** stood as the canonical PR-verification
procedure until the shape audit stated it mechanical
and issue #729 mechanized its payload: the verdict
derivation now stands in `gameright status pr-verify`,
which judges the connector's two saved reads — the
`get_check_runs` payload and the PR read — by the fixed
rules the prose carried (dedupe to the newest cluster,
settled runs only, an empty read is not a state,
mergeability as its own half) and prints the merge
verdict, or, over a merged PR read, the landing verdict.
The skill stands reduced to the invocation and the
judgement residue: making the two reads, the conflict
resolution no verdict derives (merge the base in,
regenerate, re-verify), the named `gh` boundary for what
the connector's surface does not cover — the merge
itself, reruns, issue edits, the branch-deletion read —
and the landing's hand-close when auto-close misses. The
refusal is mechanical as well as written (issue #672,
amended by #729): the skills store will not load a
bundled skill that names `get_status` except on a line
that refuses it, and it will not load verify-and-merge
itself without the command's name and the canonical
read's name — nor the command's surface without the
refusal and its symptom — so no revision of either
surface can quietly route check state through the legacy
read or retire the refusal by deleting it.
