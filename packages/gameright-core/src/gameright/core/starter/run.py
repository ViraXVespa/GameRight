from __future__ import annotations
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)


class _Run:
    """The working state of one ``build_starter`` run: its
    arguments and every value the stages below compute, held
    on one object so the stages can be separate functions."""

    def fail(self, error: str, problem: str, **extra) -> Found:
        return Found(
            lines=self.lines + [problem],
            status="FAIL",
            fields={**self.fields, "error": error, **extra},
        )
