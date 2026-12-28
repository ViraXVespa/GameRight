"""Core's setup command definition for ``setup merge-render``."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_setup_merge_render(registry: Registry) -> None:
    registry.register(
        Command(
            name="merge-render",
            group="setup",
            help="Generated surfaces, rendered at the publish (GR #2027): the on-demand render of the decoupling, in its settled form — every generative process allocates and renders at the serializing point, and the single source of truth for a rendered surface is its sources, the render a derived view no reader is owed as a committed copy. The publish-rendered surfaces (the registry surfaces, the code map, the roadmap, a carried showcase site — the surfaces that carry no decisions a branch could adjudicate) do not ride in a pull request's payload and their outputs stand unversioned as instances: the commit-time hook does not regenerate them, the pre-PR remake does not carry them, the verify read does not judge them, and the merge driver does not route their files; CI judges the registry definitions as ordinary code. They render at the Pages publish, and this act is that render: the publish pipeline fires it on the landed tree before its showcase build and publishes the document renders inside its artifact, and a seat fires it in its own tree to materialize the renders it reads (a reader that must not write pulls the published render instead). The act renders each surface through the same dispatch the commit-time hook, the merge resolver and the verify read run, twice, and the render must settle — the double-render idempotence law — then the act reads its own work back (the rendered registry surfaces stand fresh against the tree's registry, and the rendered job index agrees with it: the read-back is the surfaces' verdict, standing where a PR-time freshness gate stood before). A render that fails or does not settle, and a read-back that disagrees, fail the act in plain words, naming the surface; the surfaces already rendered stand rendered in the working tree and the act is re-runnable. The act refuses over a merge in progress (a render over a half-merged tree would bake the merge's unfinished state in) and — under --commit — over a tree carrying standing changes or standing on a detached head, because the commit carries exactly the act's outputs, onto a branch. With --commit the act stages exactly its own outputs and commits them under the tool identity (the setup ci identity: a render commit is machinery's, never a person's); in a tree carrying the publish form the act's outputs are unversioned instances, no commit carries them, and the act makes no commit. The act never pushes: its landing route is the caller's. The act runs installed from the tree it renders, so its read-back reads that tree's registry, not a published build's.",
            handler="gameright.core.mergerender:merge_render",
            args=(
                Arg(
                    "root",
                    help="Repo tree to render on (default: the project tree the working directory is in). The landed tree, in the publish pipeline's form: the checkout of the default branch the push landed on; a seat's own tree, in the materialization's form.",
                ),
                Arg(
                    "commit",
                    kind="flag",
                    help="Commit exactly the act's own outputs under the tool identity after the renders settle and the read-back stands. The tree must stand clean and on a branch; the act never pushes — the caller pushes the commit.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The merge render surface", "its renders and the commit"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_setup_merge_render
