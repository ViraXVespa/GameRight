## Retire-verify: the retirement verifier

```console
$ gameright sweep retire-verify ~/worktrees/repo/old-branch,~/worktrees/repo/done-branch
$ gameright sweep retire-verify ~/worktrees/repo/old-branch --consumer-root ~/workspace/coordination,~/workspace/tools
$ gameright sweep retire-verify ~/worktrees/repo/old-branch --no-fetch --process-table processes.tsv
```

Every multi-worktree workflow accumulates dead worktrees,
and removing the wrong one destroys unmerged work.
`retire-verify` is the gate that stands in front of any
removal: for each named directory it gathers the full
evidence set — git state (clean/dirty, branch, HEAD),
whether its commits stand in the repo's main (`--main`,
default `main`), unpushed commits, open PRs on its branch,
live-process references, and consumer references across
the config surfaces `--consumer-root` names — and renders
a disposition from a fixed table:

- **safe-to-remove** — the conjunction stands: clean
  tree, HEAD in the main ref, no unpushed commits, no
  open PR, no live-process or consumer reference.
- **holds-unmerged-work** — work a removal would
  destroy: a dirty tree, commits outside the main ref,
  or commits the remote branch has never seen.
- **disqualified** — a live reference (a process whose
  working directory or command line names the directory,
  a config surface naming its path, an open PR, linked
  worktrees standing on a main worktree) or an unreadable
  state, with the reason named.

A directory whose state cannot be read is a hold, never
a guess: an orphaned worktree, a failed status read, an
open-PR check that cannot complete, a platform with no
readable process table — each lands in `disqualified`
with its reason. The verifier only verifies: it removes
nothing and writes nothing to a candidate's working tree.
Its one write to a repo is the origin ref fetch (metadata
only), which `--no-fetch` stands down; the removal act
itself is the actuator's (issue #1048), gated on this
table.

Two evidence stated forms, stated plainly. The process
table is read from `/proc` on Linux and from the operating
system's own process calls on macOS and Windows (this process
and its ancestors never count as references); `--process-table FILE`
can supply one instead — one `pid<TAB>cwd<TAB>command line` row per
process — and where no table can be read at all, every
directory holds. Consumer references are judged over the
surfaces the caller names: a config file must name the
directory path-shaped (a bare word in prose is not a
consumer), a record (.md) matches by word boundary and is
reported but does not disqualify, a generated catalogue
(INDEX.md / INDEX.json) names every entry by construction
and is never a consumer, and a candidate's own files are
never its own consumer. With no surfaces named, the
report says so on its face — a safe verdict is always
read against the surfaces that were actually checked.
