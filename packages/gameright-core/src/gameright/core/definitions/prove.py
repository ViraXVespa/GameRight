"""Core's prove command definitions."""
from __future__ import annotations

from ..registry import Arg, Command, Registry


def register_prove(registry: Registry) -> None:
    registry.register(
        Command(
            name="deps",
            group="prove",
            help="Check this machine against the toolsets' and the tree's deps manifests: every dep they need, found or missing.",
            handler="gameright.core.deps:deps",
            args=(
                Arg(
                    "root",
                    help="Tree whose carried deps declaration is judged with the toolsets' manifests (default: the tree the working directory stands in, found by walking up for the nearest deps declaration).",
                ),
            ),
            access="read",
        )
    )
