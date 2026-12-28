"""The allocation plan: what the merge act assigns, and what
follows each assignment (GR #2424).

The plan is computed from the merged tree itself, in the
changelog merge act's form: every working file standing takes
its family's next number — one past the standing maximum, in
the family's standing padding — in landing order (the file's
first appearance in the tree's history; ties by name, the
pool's own rule). A family's holes stand: the plan never fills
one, as the chain never renumbers a standing entry.

Each assignment carries its re-key set, computed here and
verified again in the act: the references that name the old
stem in the file's own suite directory (sibling imports and
stem references — split parts import each other), the suite's
shard-weights table (the committed seed; the board act re-earns
it from landed logs, and the seed's re-key keeps the interim
price honest), and ``design/platform_cases.yaml`` (the live
binding the held set derives from). References standing on a
named historical surface — ``design/prove_rules.yaml``'s
diff-drift pairs, confessed namings that are history by that
surface's own form — are classified, never re-keyed: the act
does not rewrite history. Any other reference the re-key cannot
classify is a problem, and the act refuses on it by name.

A working file carrying a file-cap baseline claim is a
problem, stated plainly: the claim's record names the path,
and re-keying claims is outside this act's form — the refusal
stands where the boundary is, rather than the act growing a
second surface's machinery.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from ..found import _git
from .discover import Family, discover

HISTORICAL_SURFACES = {"design/prove_rules.yaml"}


@dataclass
class Step:
    """One assignment: a rename and the re-keys that follow it."""

    old_path: Path
    new_path: Path
    family: str
    number: int
    rekeys: dict[Path, int] = field(default_factory=dict)  # file -> substitutions


@dataclass
class Plan:
    steps: list[Step] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def _history_index(root: Path) -> dict[str, int]:
    """The tree's commits in landing order, by hash. A tree git
    cannot read yields an empty index, and order falls to names
    — the plan's specimen form."""
    code, out, _err = _git(root, "log", "--reverse", "--format=%H")
    if code != 0:
        return {}
    return {h: i for i, h in enumerate(out.split())}


def _landing_key(
    root: Path, path: Path, history: dict[str, int]
) -> tuple[int, str]:
    """A working file's landing order key: the position of the
    first commit that added it, then its name."""
    rel = path.relative_to(root).as_posix()
    code, out, _err = _git(root, "log", "--reverse", "--diff-filter=A",
                           "--format=%H", "--", rel)
    first = out.split()[0] if code == 0 and out.split() else ""
    return (history.get(first, 0), path.name)


def _stem_pattern(stem: str) -> re.Pattern[str]:
    """The old stem as a reference: not the tail of a longer
    identifier, and not the head of a longer number (a short
    stem never matches inside a longer number's digits)."""
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(stem) + r"(?!\d)")


def _weights_table(root: Path, directory: Path) -> Path | None:
    """The shard-weights table governing a suite directory: the
    nearest one standing at or above it, up to the tree root."""
    here = directory
    while True:
        candidate = here / "shard-weights.json"
        if candidate.is_file():
            return candidate
        if here == root or here.parent == here:
            return None
        here = here.parent


def _rekey_files(root: Path, family: Family) -> list[Path]:
    files = sorted(family.directory.glob("*.py"))
    table = _weights_table(root, family.directory)
    if table is not None and table not in files:
        files.append(table)
    cases = root / "design" / "platform_cases.yaml"
    if cases.is_file() and cases not in files:
        files.append(cases)
    return files


def _baseline_claimed(root: Path, path: Path) -> bool:
    """A working file stands claimed by a baseline record when a
    record under state/baseline-records names its path."""
    records = root / "state" / "baseline-records"
    if not records.is_dir():
        return False
    needle = f'"path": "{path.relative_to(root).as_posix()}"'
    for record in records.rglob("*.json"):
        try:
            if needle in record.read_text(encoding="utf-8"):
                return True
        except OSError:
            continue
    return False


def _reference_files(root: Path, stem: str) -> list[str] | None:
    """Every tracked file naming ``stem``, via git grep; None
    when git cannot read the tree (the caller degrades to the
    re-key set alone, and says so in its problems)."""
    code, out, _err = _git(root, "grep", "-l", "-F", stem)
    if code not in (0, 1):
        return None
    return [line for line in out.splitlines() if line.strip()]


def plan_assignments(root: Path) -> Plan:
    """Compute the whole plan from the standing tree."""
    plan = Plan()
    families = discover(root)
    history = _history_index(root)
    for family in families:
        if not family.working:
            continue
        problem = family.padding_problem()
        if problem:
            plan.problems.append(problem)
            continue
        ordered = sorted(
            family.working, key=lambda w: _landing_key(root, w.path, history)
        )
        number = family.next_number
        for working in ordered:
            if _baseline_claimed(root, working.path):
                plan.problems.append(
                    f"{working.path.relative_to(root).as_posix()} carries a "
                    "baseline claim naming its path; the merge act does not "
                    "re-key claims — the claim's own act renames it first"
                )
                continue
            written = family.written(number)
            new_path = family.directory / f"{family.stem}_{written}.py"
            if new_path.exists():
                plan.problems.append(
                    f"{new_path.relative_to(root).as_posix()} already stands; "
                    f"the family's next number is not {written}"
                )
                continue
            step = Step(working.path, new_path, family.stem, number)
            pattern = _stem_pattern(working.stem)
            for candidate in _rekey_files(root, family):
                try:
                    text = candidate.read_text(encoding="utf-8")
                except OSError:
                    continue
                count = len(pattern.findall(text))
                if count:
                    step.rekeys[candidate] = count
            plan.steps.append(step)
            _classify_references(root, plan, step)
            number += 1
    return plan


def _classify_references(root: Path, plan: Plan, step: Step) -> None:
    """Every tracked reference to the working stem stands
    classified: covered by the step's re-key set, the renamed
    file itself, a named historical surface — or a problem."""
    stem = step.old_path.name[:-3]
    files = _reference_files(root, stem)
    if files is None:
        plan.problems.append(
            f"git could not read the tree's references to {stem}; "
            "the act cannot classify what follows its rename"
        )
        return
    covered = {p.relative_to(root).as_posix() for p in step.rekeys}
    covered.add(step.old_path.relative_to(root).as_posix())
    for rel in files:
        if rel in covered or rel in HISTORICAL_SURFACES:
            continue
        plan.problems.append(
            f"{rel} names {stem} outside the re-key set and the named "
            "historical surfaces; the act does not guess at it"
        )
