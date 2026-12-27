"""The merge act: `gameright setup merge-render` (GR #2027).

The decoupling's rendering half. Every generative process
allocates and renders at the serializing point — the merge
onto the default branch, in landing order — never in-branch
against a moving base (the Author's doctrine, 2026-12-26).
The surfaces that carry no decisions a branch could
adjudicate — the registry surfaces, the code map, the
roadmap, the showcase — therefore do not ride in a pull
request's payload: no commit-time hook regenerates them, no
pre-PR remake carries them, no verify read judges their
committed copies, and the merge driver does not route their
files. CI's part is conformance: the registry definitions
ride as ordinary code and are judged as code.

What renders them is this act, fired by the push to the
default branch (`.github/workflows/merge-render.yml`, the
freeze-pull-generate decision's vehicle: "a workflow fired
by the push to main regenerates every generated surface in
place on the merged tree and commits the result to main
itself. No agents, no regeneration PRs."). The act renders
each merge-rendered surface over the merged tree through
the standing dispatch (`commitrender._render_surface` —
the same dispatch the hook, the resolver and the verify
read run), twice, and the render must settle; then it
reads its own work back — for the registry surfaces, the
rendered files stand fresh against the landed registry
and the job index agrees with it — and, under `--commit`,
commits exactly its own outputs under the tool identity.
The act never pushes: the workflow that fires it pushes,
which is the landing route the act names in its report.

The act runs installed from the merged tree (the workflow
installs the checkout it renders), so its read-back reads
the landed registry, not a published build's. A render that
fails, a render that does not settle, and a read-back that
disagrees each fail the act in plain words — a failed
render is a signal (the workflow run stands red on the
default branch), never a silence.
"""
from __future__ import annotations
from .run import merge_render, merge_render_run  # noqa: F401
