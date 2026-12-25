## Pushing a media repo: the slice-push procedure

Media work piles up in git fast, and past a few gigabytes a
push stops being a push. This note is the procedure for that
wall — a procedure, not a tool: two commands and a worktree
discipline, whose value is judgement — when a push needs
slicing, how the replay is verified — not mechanism. It
was proved on the
isekai-time repo on 2026-12-11, landing a ~5.3 GB media
history on GitHub (final push `7e6220c..8f58d87`).

**The failure it answers.** A push whose new objects total
several gigabytes dies mid-transfer — `send-pack: unexpected
disconnect while reading sideband packet`, the remote end
hung up — on isekai-time after ~41 minutes. No single file
needs to break GitHub's 100 MB per-file limit (the largest
file in that history was 56.5 MB); the aggregate pack is the
wall. Tuning does not save it: a retry over HTTP/1.1 with a
2 GB `http.postBuffer` died the same way after ~21 minutes.
Git LFS is not the answer at this size either (1 GB free
quota). Nothing is lost when a push dies this way: every
commit is still safe locally.

**Precondition.** The oversized history must be unpublished
— local-only commits nobody else has based work on. Slicing
rewrites those commits' granularity — content and final
tree unchanged — so it is only available before the history
first reaches the remote. A stack that is already pushed
needs a different conversation.

**The procedure.**

1. Make a side worktree at the parent of the unpublished
   stack: `git worktree add <side-dir> <parent-commit>`. The
   main checkout is not touched until the end.
2. In the worktree, re-commit the stack's content as a
   series of slice commits, each under ~1 GB, grouped by
   directory. The isekai-time run: a first small slice for
   the `.gitignore` change, then `harvest/x-media-files`
   in 3 slices, then
   `depthdriver/sources/video` in 10 slices batched by
   directory. Push each slice as it lands; never run two
   pushes at once.
3. Cherry-pick the ordinary commits that sat on top of the
   re-sliced commit onto the slice tip, in order, still in
   the worktree (46 commits in the proved run).
4. **Verify before pushing the replay:** the tree at the
   cherry-picked tip must be identical to the local branch's
   HEAD tree — compare `git rev-parse <tip>^{tree}` with
   `git rev-parse HEAD^{tree}` in the main checkout. Equal
   tree hashes are the whole proof: the replayed history
   delivers exactly the original stack's content. If they
   differ, stop: do not push, and do not repoint anything.
5. Push the cherry-picked stack from the worktree.
6. Repoint the local branch to the pushed tip with
   `git reset --keep`. The `--keep` is the point: the branch
   moves without touching working-tree files, so uncommitted
   work in the main checkout (on isekai-time: a database,
   generation bookkeeping) survives untouched, uncommitted.
7. Verify the end state — local `main` equals `origin/main`
   — then remove the side worktree and any slice scripts.

**The standing lesson.** Commit media in slices under
~1 GB as you go. This procedure is the rescue for a history
that has already accumulated; a repo that lands its media
in small commits never needs it.
