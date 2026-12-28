"""The test modules a tree hands to its platform sweep (GR #2291).

``design/platform_cases.yaml`` lists, under each case's
``tests:``, the unittest modules that case runs. Those modules
leave the per-change suite runs: the suite runners read this
set and skip them, and ``gameright prove platform`` runs them.
"""
from __future__ import annotations

from pathlib import Path

PLATFORM_CASES_FILE = "design/platform_cases.yaml"


class PlatformTestsError(ValueError):
    """The platform cases file stands but cannot be read."""


def read_declaration(root: Path) -> dict | None:
    """The parsed platform cases file, or None when the tree has none."""
    from .doclayout import tree_path
    from .found import _subset_scan_problem, parse_routes

    path = tree_path(root, PLATFORM_CASES_FILE)
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise PlatformTestsError(f"{PLATFORM_CASES_FILE} cannot be read: {exc}") from None
    problem = _subset_scan_problem(text, "platform-cases", lambda line: line[:80])
    if problem:
        raise PlatformTestsError(f"{PLATFORM_CASES_FILE} is not readable: {problem}")
    return parse_routes(text)


def migrated_tests(root: Path) -> frozenset[str]:
    """Every repo-relative test module the platform cases hold."""
    data = read_declaration(root)
    cases = (data or {}).get("cases")
    if not isinstance(cases, dict):
        return frozenset()
    held: set[str] = set()
    for spec in cases.values():
        tests = spec.get("tests") if isinstance(spec, dict) else None
        if isinstance(tests, list):
            held.update(str(t).strip().replace("\\", "/") for t in tests)
    return frozenset(held)


def held_in_suite(suite_dir: str | Path) -> frozenset[str]:
    """The module names of one suite directory that the platform
    cases of the tree above it hold."""
    here = Path(suite_dir).resolve()
    for root in here.parents:
        if not (root / ".git").exists() and not (root / "design").is_dir() \
                and not (root / "documentation").is_dir():
            continue
        held = migrated_tests(root)
        if held:
            prefix = here.relative_to(root).as_posix() + "/"
            return frozenset(
                rel[len(prefix):-3] for rel in held
                if rel.startswith(prefix) and rel.endswith(".py")
                and "/" not in rel[len(prefix):])
        if (root / ".git").exists():
            break
    return frozenset()
