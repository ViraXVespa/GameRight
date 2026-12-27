"""The on-demand render: `gameright setup merge-render` (GR #2027).

The decoupling's rendering half, in its settled form.
Every generative process allocates and renders at the
serializing point (the Author's doctrine, 2026-12-26),
and the single source of truth for a rendered surface is
its sources: the render is a derived view, and no reader
is owed a committed copy. The surfaces that carry no
decisions a branch could adjudicate — the registry
surfaces, the code map, the roadmap, the showcase —
therefore do not ride in a pull request's payload: no
commit-time hook regenerates them, no pre-PR remake
carries them, no verify read judges them, and the merge
driver does not route their files. Their outputs stand
unversioned as instances and render at the Pages
publish. CI's part is conformance: the registry
definitions ride as ordinary code and are judged as code.

What renders them is this act — the publish pipeline's
act and a seat's materialization in one command. The
Pages pipeline fires it on the landed tree before its
showcase build and publishes the document renders inside
its artifact; a seat fires it in its own tree to stand
the renders it reads; a reader that must not write pulls
the published render instead. The act renders each
publish-rendered surface over the tree as it stands
through the standing dispatch
(`commitrender._render_surface` — the same dispatch the
hook, the resolver and the verify read run), twice, and
the render must settle; then it reads its own work back
— for the registry surfaces, the rendered files stand
fresh against the landed registry and the job index
agrees with it. Under `--commit` it commits exactly its
own outputs under the tool identity where they stand
versioned; in a tree carrying the publish form its
outputs are unversioned instances and it makes no
commit. The act never pushes.

The act runs installed from the tree it renders (the
publish pipeline installs the checkout it renders), so
its read-back reads that tree's registry, not a
published build's. A render that fails, a render that
does not settle, and a read-back that disagrees each
fail the act in plain words — a failed render is a
signal, never a silence.
"""
from __future__ import annotations
from .run import merge_render, merge_render_run  # noqa: F401
