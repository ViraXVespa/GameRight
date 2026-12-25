## `gameright setup hooks`: generated files, regenerated at commit time

A generated file regenerates in the commit that touches its
sources, and the regenerated file rides that same commit
(issue #1213) — nobody thinks about the surfaces, and
nobody thinks about committing them either; CI checks them
and never authors. The install (the default act) writes a
pre-commit hook into this clone's hooks directory: a
generated shim, stamped with the writing version, naming
the interpreter that installed it. Hooks are the clone's
own and never committed; an existing hook this tool did not
write is never overwritten, and refuses the install in
plain words. Inside a commit, the hook reads the merge
driver's declarations and regenerates the surfaces whose
inputs the commit touches — a surface's inputs are its
declared sources and its own outputs — each rendering
twice through the same dispatch the merge resolver and
the verify read run, and required to settle. What the
renders change is staged, so it rides the commit being
made; a commit touching no generated input passes on one
read. The benchmark summaries stand outside the set: that
component's retirement is graded on its own issue, and a
record under that grade is not re-rendered here.

Two refusals guard the act, both in plain words. The
renders read the working tree, so a commit whose triggered
surfaces' inputs or outputs carry changes standing outside
the commit (unstaged or untracked) is refused — commit or
stash them first — rather than bake uncommitted state into
the commit's surfaces; the baselines derivation measures
the whole tree, so its trigger widens that refusal to
every standing change. And the baselines render is the
landing derivation itself: MERGE_HEAD while a merge stands,
the commit being formed (written as an unreachable claims
commit so the derivation can read its recorded claims) on
an ordinary commit — so growth beyond the change's
recorded claims refuses the commit in the derivation's own
words, and a raise still takes its recorded, deliberate
act before the commit. The roadmap's two passes stand on
one board, as the verify read's do: the first captures the
board it read, the second renders against the snapshot.
`--check` reads the installed hook's drift from a fresh
generation and writes nothing; `--uninstall` removes the
hook this tool wrote.

```
gameright setup hooks              # install (or refresh) this clone's hook
gameright setup hooks --check      # read the installed hook's drift
gameright setup hooks --uninstall  # remove the hook this tool wrote
```
