# The worktree queue (GR #1731/#1958; the full form, GR #2246)

Status: current plan
Read when: signal — the worktree queue: the mechanical prepper for the GUIP lifecycle

The worktree queue is the signal chain's mechanical
prepper for the whole GUIP lifecycle (the loop in
[guip.md](../protocol/guip.md)): when a job comes
in it preps the repo(s) and protocol docs the
worker(s) will require, re-preps the worktree at
every phase change, keeps the job's flags, and at
the end cleans the tree and releases its slot. No
worker assembles its own ground: the queue is the
one mechanical hand on a job's file and repo state.

The pool's premise (the Author's correction,
2026-12-27): "I feel like TMPDIR is the wrong way.
The standing pool of worktrees per repo should stay
fixed to whatever seat arrangement a surface has,
so there's no waste leftover to worry about." The
pool per repo is fixed to the surface's seat
arrangement: each seat's slot is a standing dir
holding the seat's own storage — scratch and venvs
live inside the slot, cleaned in place between
phases by the queue's own acts, never created per
act, never left behind. The slots stand on the
home volume because the pool stands there: the
ground the per-act TMPDIR form cured — a small /tmp
that heavy builds outgrow — is preserved
structurally, not re-cured per act.

| Job | Open |
| --- | --- |
| The design, in the Author's words | [signal-worktree-assignment-pool-author-design.md](signal-worktree-assignment-pool-author-design.md) |
| The form | [signal-worktree-assignment-pool-form.md](signal-worktree-assignment-pool-form.md) |
| The routing is a variable; scope: every specialized protocol | [signal-worktree-assignment-pool-routing-and-scope.md](signal-worktree-assignment-pool-routing-and-scope.md) |
| Standing state: the landed first slices | [signal-worktree-assignment-pool-standing-state.md](signal-worktree-assignment-pool-standing-state.md) |
