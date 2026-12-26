from __future__ import annotations
from pathlib import Path

from ..doclayout import tree_path

from .routes import read_routes


def _routes_data(root: Path) -> tuple[dict | None, str]:
    """(data, problem) for the tree's design/routes.yaml.

    (None, "") when the tree has no routes file: each consumer
    maps that to its own undeclared answer (a default, an empty
    list, a None section), so the mapping stays at the consumer.
    A present-but-broken file comes back as the problem
    read_routes names — reported by the consumer, never silently
    defaulted past."""
    routes_path = tree_path(root, 'design') / "routes.yaml"
    if not routes_path.exists():
        return None, ""
    return read_routes(routes_path)
