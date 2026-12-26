"""The pool registry: the surveyed pools, by name."""
from __future__ import annotations


class PoolRegistry:
    """Pools are registered once, by their survey name."""

    def __init__(self) -> None:
        self._pools: dict[str, str] = {}

    def register(self, name: str, location: str) -> None:
        """Register a pool. A name already registered is refused:
        two pools sharing a survey name would merge their samples.
        """
        if name in self._pools:
            raise ValueError(f"pool already registered: {name}")
        self._pools[name] = location

    def location(self, name: str) -> str:
        return self._pools[name]

    def names(self) -> list[str]:
        return sorted(self._pools)
