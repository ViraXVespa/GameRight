"""Core's setup command definition for ``setup merge-render``."""
from __future__ import annotations

from ..registry import Arg, Command, Registry


def register_setup_merge_render(registry: Registry) -> None:
    registry.register(
        Command(
            name="merge-render",
            group="setup",
            help="Generated surfaces, rendered at the merge (GR #2027): the merge act of the decoupling — every generative process allocates and renders at the serializing point, the merge onto the default branch, never in-branch against a moving base. The merge-rendered surfaces (the registry surfaces, the code map, the roadmap, a carried showcase site — the surfaces that carry no decisions a branch could adjudicate) do not ride in a pull request's payload: the commit-time hook does not regenerate them, the pre-PR remake does not carry them, the verify read does not judge their committed copies, and the merge driver does not route their files; CI judges the registry definitions as ordinary code. This act renders them on the merged tree: each surface through the same dispatch the commit-time hook, the merge resolver and the verify read run, twice, and the render must settle — the double-render idempotence law — then the act reads its own work back (the rendered registry surfaces stand fresh against the landed registry, and the rendered job index agrees with it: the read-back is the surfaces' verdict, standing where a PR-time freshness gate stood before). A render that fails or does not settle, and a read-back that disagrees, fail the act in plain words, naming the surface; the surfaces already rendered stand rendered in the working tree and the act is re-runnable. The act refuses over a merge in progress (a render over a half-merged tree would bake the merge's unfinished state in) and — under --commit — over a tree carrying standing changes or standing on a detached head, because the commit carries exactly the act's outputs, onto a branch. With --commit the act stages exactly its own outputs (never the tree's ignored derived outputs — the unversioned instances, the MCP catalogue and the rendered site, no commit carries) and commits them under the tool identity (the setup ci identity: a merge-render commit is machinery's, never a person's), the commit naming the landing it renders for. The act never pushes: its landing route is the caller's — the merge-render workflow (.github/workflows/merge-render.yml) fires it on the push to the default branch and pushes its commit, the freeze-pull-generate decision's form. The act runs installed from the merged tree, so its read-back reads the landed registry, not a published build's.",
            handler="gameright.core.mergerender:merge_render",
            args=(
                Arg(
                    "root",
                    help="Repo tree to render on (default: the project tree the working directory is in). The merged tree, in the workflow's form: the checkout of the default branch the push landed on.",
                ),
                Arg(
                    "commit",
                    kind="flag",
                    help="Commit exactly the act's own outputs under the tool identity after the renders settle and the read-back stands. The tree must stand clean and on a branch; the act never pushes — the caller pushes the commit.",
                ),
            ),
        )
    )
