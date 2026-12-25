## `gameright setup verify`: generated files, verified against their sources

The verify-only read (issue #1307): every surface the merge
driver declares is rendered twice in a scratch worktree of
the committed tree (HEAD) — one worktree per surface, so
each surface is judged against the judged tree alone, the
two passes standing on one board snapshot — and the
committed files are compared against the settled render.
The judged tree is never written; each scratch worktree is
removed in the act.

Each surface is judged in its own adjudicated form. A
tree-input surface standing behind its render FAILs the
read, naming the surface and its stale paths; a declared
output that does not stand in the judged tree at all is
judged as a materialization, not a staleness (issue
#1747): the unversioned instances — a baseline's folded
JSON, the MCP catalogue, the rendered site — carry no
committed copy to keep fresh, so the render's settle is
their whole judgement and the read names them
materialized. A render that does not settle FAILs as a
render defect; a render that refuses — the baselines
derivation's beyond-claim refusal among them — FAILs with
the refusal's own words. The
roadmap's render takes the live board, an input outside the
tree: standing behind the board read is a regeneration note,
never a failure — `doc roadmap check`'s standing discipline —
and a roadmap render that cannot complete leaves the surface
named unverified. In a coupled tree, a surface whose render
an unconsumed toolset registers is named not verified, never
failed (issue #826).

This is the read the checks workflow's generated-surfaces
job runs (see `setup ci` above): CI checks that committed
generated files match their sources and authors nothing —
no bot-authored commits, no bot-authored PRs. By hand it is
the catch for a commit made without the hook.

```
gameright setup verify             # the read, on this tree
```
