"""Discovery for the split test files' allocation (GR #2424).

A numbered test family stands in one suite directory as a base
stem and its numbered parts: ``test_<family>.py`` may stand
beside ``test_<family>_1.py`` … ``test_<family>_N.py``, the
number an allocation a landing used to make in-branch against
the moving base (GR #2207's census, entry 21). A part that
awaits its number rides the working name
``test_<family>_next_<slug>.py`` — the slug unique by
construction (the landing's card, with a distinguisher where
one landing births more than one part in a family).

Discovery reads the standing tree only: every directory named
``tests`` (the root's and each package's), skipping build
copies and caches. It reports, per (directory, family), the
standing numbers in the written forms they stand in — the
padding is a family's own convention, read from its standing
names, never imposed — and the working files awaiting
allocation. Holes in a family's numbers stand as they are:
nothing here, or anywhere, judges consecutiveness.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

WORKING_RE = re.compile(r"^(test_.+)_next_([a-z0-9]+(?:_[a-z0-9]+)*)$")
NUMBERED_RE = re.compile(r"^(test_.+)_(\d+)$")

SKIP_DIRS = {".git", "build", "node_modules", "__pycache__"}


@dataclass
class WorkingFile:
    """One part awaiting its family's next number."""

    path: Path
    family: str  # the full stem prefix, e.g. "test_domainread"
    slug: str

    @property
    def stem(self) -> str:
        return self.path.name[:-3]


@dataclass
class Family:
    """One family's standing state in one suite directory."""

    directory: Path
    stem: str  # e.g. "test_domainread"
    numbers: dict[int, str] = field(default_factory=dict)  # value -> written form
    working: list[WorkingFile] = field(default_factory=list)

    @property
    def next_number(self) -> int:
        return max(self.numbers) + 1 if self.numbers else 1

    def _small_forms(self) -> dict[int, str]:
        """The written forms of the standing numbers under ten —
        the numbers a padding convention shows itself on."""
        return {v: f for v, f in self.numbers.items() if v < 10}

    def written(self, number: int) -> str:
        """The family's written form for ``number``: zero-padded
        to its standing width where its small numbers stand
        padded, else plain."""
        small = self._small_forms()
        if any(len(f) > 1 for f in small.values()):
            width = max(len(f) for f in self.numbers.values())
            return str(number).zfill(width)
        return str(number)

    def padding_problem(self) -> str | None:
        """A family whose small numbers stand in both forms —
        some padded, some plain — states no convention the act
        can extend; that is a refusal, named here."""
        small = self._small_forms()
        padded = [f for f in small.values() if len(f) > 1]
        plain = [f for f in small.values() if len(f) == 1]
        if padded and plain:
            return (
                f"family {self.stem} in {self.directory} mixes padded "
                f"and plain standing numbers ({', '.join(sorted(small.values()))}); "
                "its padding convention is not stated by its names"
            )
        return None


def suite_dirs(root: Path) -> list[Path]:
    """Every directory named ``tests`` in the tree, sorted —
    build copies and caches skipped, so a built tree's duplicate
    suites never double-count a family."""
    found: list[Path] = []
    for dirpath, dirnames, _files in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        if Path(dirpath).name == "tests":
            found.append(Path(dirpath))
    return sorted(found)


def discover(root: Path) -> list[Family]:
    """All families standing in the tree, by (directory, stem)."""
    families: dict[tuple[Path, str], Family] = {}
    for directory in suite_dirs(root):
        for path in sorted(directory.glob("test_*.py")):
            stem = path.name[:-3]
            working_match = WORKING_RE.match(stem)
            if working_match:
                family_stem, slug = working_match.groups()
                family = families.setdefault(
                    (directory, family_stem), Family(directory, family_stem)
                )
                family.working.append(WorkingFile(path, family_stem, slug))
                continue
            numbered_match = NUMBERED_RE.match(stem)
            if numbered_match:
                family_stem, written = numbered_match.groups()
                family = families.setdefault(
                    (directory, family_stem), Family(directory, family_stem)
                )
                family.numbers[int(written)] = written
    return [families[key] for key in sorted(families, key=lambda k: (str(k[0]), k[1]))]
