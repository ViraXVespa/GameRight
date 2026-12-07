"""The shared result shape every godot-qa checker returns.

A checker is a read-only sweep over a Godot project tree that answers
one question (where is code duplicated? what is unreachable?). Each
returns a Report: a status in the demo tools' RESULT grammar
(PASS / FAIL / INFO), per-kind counts, the finding rows as data, and
summary-first printable lines (counts first, then the top rows; the
full row set is always in `rows`, never only in the printed lines).
Checkers never write into the target tree.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Report:
    checker: str
    status: str  # "PASS" | "FAIL" | "INFO"
    counts: dict[str, int]
    rows: list[dict[str, Any]]
    lines: list[str]
    fields: dict[str, Any] = field(default_factory=dict)
    data: dict[str, Any] = field(default_factory=dict)

    def result_line(self) -> str:
        """One machine-readable line, in the demo tools' RESULT grammar."""
        bits = " ".join("%s=%s" % (k, v) for k, v in self.fields.items())
        return ("RESULT %s %s" % (self.status, bits)).rstrip()


@dataclass(frozen=True)
class Checker:
    """One registered checker: a name, a one-line purpose, and its run.

    The hygiene suite grows by adding entries to checkers.CHECKERS;
    a checker module only has to provide `run(root, **options) ->
    Report` with the checker's own options as keyword arguments.
    """

    name: str
    purpose: str
    module: str  # dotted module providing run()

    def run(self, root: Path, **options: Any) -> Report:
        import importlib

        return importlib.import_module(self.module).run(root, **options)
