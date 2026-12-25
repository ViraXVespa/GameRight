## `gameright setup generate`: generated files, pulled and remade before a PR opens

The pre-PR act (issue #1505): one call performs the pull
and the remake as a single programmatic step in the seat's
own tree, before the PR opens. The pull fetches the
remote's default branch and judges the current branch's
currency with it; a merge (or a fast-forward of the
default branch itself) runs only when `--merge` asks for
it — unasked, a branch standing behind refuses in plain
words naming the merge it did not run, because a
regeneration does not move a branch unasked in whatever
tree it is invoked in (issue #1676: the default-on merge
ran silently in two review trees standing on another
author's branches, and each composition was cured by
hand). Asked, the merge stands as the report's headline,
its line first. The remake then regenerates every surface
the merge driver declares, through the same render
dispatch the commit-time hook, the merge resolver and
the verify read run — each surface twice, and it must
settle — and what the renders changed is staged, in the
commit-time hook's form, so the seat's next commit
carries the composed surfaces. The roadmap's two passes
stand on one board snapshot; the baselines render is the
landing derivation naming the pulled ref, or HEAD when
the branch already stood current, and growth beyond
every recorded claim refuses the act in the derivation's
own words.

The refusals are plain: a merge already in progress, a
detached head, a branch standing behind the default with
no merge asked, and a pull whose merge stops on
conflicts — the generated ones name `setup merge-driver`,
the rest are a person's, the merge stands exactly as it
stopped, and nothing is rendered over a half-merged
tree. The act never pushes and never opens the PR: it is
the step the seat form runs immediately before, so a PR's
first board round reads the work, not the drift.
`--no-pull` runs the remake alone over the standing tree.

```
gameright setup generate             # fetch, judge, remake, stage — before the PR opens
gameright setup generate --merge     # the pull merges first, announced as the headline
gameright setup generate --no-pull   # the remake alone, over the standing tree
```
