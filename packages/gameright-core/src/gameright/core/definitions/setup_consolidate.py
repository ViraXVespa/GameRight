"""Core's setup command definitions, from ``setup consolidate`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, stand_down


def register_setup_consolidate(registry: Registry) -> None:
    registry.register(
        Command(
            name="consolidate",
            group="setup",
            help="Generated-file consolidation as one script call (issue #1403): the post-merge sibling of setup generate. The act aligns every declared version stamp to the newest version the changelog records — a stamp no changelog entry records is the named inconsistency and stops the act in plain words — then renders every surface the merge driver declares, ungated, through the same dispatch the commit-time hook, the merge resolver, the verify read and setup generate run, each surface judged settled by rendering twice and comparing every output byte for byte. The baselines render is the standing derivation: it banks the raises the renders measure, and the derivation itself composes resolve records over a standing fork (issue #1874), so a forked chain is the act's course, not its refusal; a raise beyond every recorded claim refuses the act in the derivation's own words and nothing commits. With --commit the act stages exactly its own outputs — the renders' outputs and the stamp leg's moved files, nothing else the tree carries — commits them under the tool identity (the setup ci identity: a consolidation commit is machinery's, never a person's), and runs the verify read over the committed tree, reporting its verdict as the act's own; without it the outputs stand in the working tree and the report names the read that judges them once committed. The act never pushes and never moves a branch (issue #1676): its landing route is the caller's. No seat judgment stands inside the act — the stamps, the renders, the banking and the commit are the tree's own machinery, sequenced; it is the call the generated-stale loop's course drives after a landing moves a generated source, and the call a seat runs by hand in the same place, instead of re-deriving surfaces by hand.",
            handler="gameright.core.consolidate:consolidate",
            args=(
                Arg(
                    "root",
                    help="Repo tree to consolidate (default: the project tree the working directory is in).",
                ),
                Arg(
                    "commit",
                    kind="flag",
                    help="Commit the act's outputs under the tool identity and verify the committed tree. The tree must stand clean before the act and on a branch: the commit carries exactly the act's outputs, so standing changes are refused in plain words rather than swept in, and a detached head is refused rather than committed onto. Without the flag the outputs stand in the working tree, uncommitted.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The consolidation surface", "its stamps, renders and commit"
    ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_setup_consolidate
