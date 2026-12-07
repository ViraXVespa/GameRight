"""The checker registry: the godot-qa kit's one list of checkers.

The tools audit frames this kit as the home of the GDScript hygiene
suite. dupes and unused are the first two checkers; later hygiene
checkers (the demo lint family's read-only remainder) slot in by
adding one entry here and one module with a `run()` — the CLI, the
`python -m godot_qa` entry and any host surface (such as
`gameright prove`) all read this registry, so a new checker appears
everywhere at once.
"""
from __future__ import annotations

from .model import Checker

CHECKERS: dict[str, Checker] = {
    "dupes": Checker(
        name="dupes",
        purpose="Duplicate functions, repeated blocks and literal-blind repeats (runs, clones).",
        module="godot_qa.dupes",
    ),
    "unused": Checker(
        name="unused",
        purpose="Unreachable files, funcs and vars, by reference graph from the project's real roots.",
        module="godot_qa.unused",
    ),
}


def names() -> list[str]:
    return sorted(CHECKERS)


def get(name: str) -> Checker:
    try:
        return CHECKERS[name]
    except KeyError:
        raise KeyError("unknown checker %r (have: %s)" % (name, ", ".join(names()))) from None
