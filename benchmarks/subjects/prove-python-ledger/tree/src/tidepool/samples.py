"""The sample log: species counts recorded per pool."""
from __future__ import annotations


class SampleLog:
    """Counts are kept per (pool, species); statistics are computed
    over the recorded counts for one species across all pools."""

    def __init__(self) -> None:
        self._counts: dict[tuple[str, str], list[int]] = {}

    def add(self, pool: str, species: str, count: int) -> None:
        if count < 0:
            raise ValueError("a count cannot be negative")
        self._counts.setdefault((pool, species), []).append(count)

    def counts(self, species: str) -> list[int]:
        out: list[int] = []
        for (_pool, sp), values in sorted(self._counts.items()):
            if sp == species:
                out.extend(values)
        return out

    def mean_count(self, species: str) -> float:
        """The mean recorded count for a species. A species with no
        samples has no mean — asking for one is an error, not a 0.
        """
        values = self.counts(species)
        if not values:
            raise ValueError(f"no samples recorded for {species}")
        return sum(values) / len(values)

    def total(self) -> int:
        return sum(sum(v) for v in self._counts.values())
