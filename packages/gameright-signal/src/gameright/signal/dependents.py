"""The prerequisite row's dependents read, scoped to the
closing issue's neighborhood (issue #1259).

The shipped reconciler read (``boardstate.read_board``)
walks every open issue. That read stays the reconciler's,
and it is the wrong read for one closing: a proof window
held a pass on it for about a minute. This module reads
one issue. Its native links are that issue's ``blocked_by``
set. Its dependents are the issues that list it as a
blocker — its own ``blocking`` set, plus a dependent of
one of those native links whose own ``blocked_by`` names
this issue. Nothing here takes a board, and nothing here
calls ``read_board``.
"""

from __future__ import annotations

from dataclasses import dataclass


def _numbers(rows) -> list[int]:
    found: list[int] = []
    for row in rows or []:
        if isinstance(row, int):
            number = row
        elif isinstance(row, dict) and row.get("number") is not None:
            number = int(row["number"])
        else:
            continue
        if number not in found:
            found.append(number)
    return found


@dataclass
class Neighborhood:
    """One closing's scoped read. ``dependents`` is who the
    prerequisite row delivers to."""

    native_links: list[int]
    dependents: list[int]


def read_neighborhood(repo: str, number: int, *,
                      blocked_by, blocking) -> Neighborhood:
    """The closed issue's neighborhood.

    ``blocked_by(repo, number)`` and ``blocking(repo, number)``
    are one issue's dependency reads (numbers, or rows that
    carry ``number``). They are called for this issue and,
    where a native link has dependents of its own, for those
    dependents' blocker lists — never for the rest of the
    board."""
    number = int(number)
    incoming = _numbers(blocked_by(repo, number))
    direct = [n for n in _numbers(blocking(repo, number))
              if n != number]
    extra: list[int] = []
    for link in incoming:
        for dep in _numbers(blocking(repo, link)):
            if dep == number or dep in direct or dep in extra:
                continue
            blockers = _numbers(blocked_by(repo, dep))
            if number in blockers:
                extra.append(dep)
    return Neighborhood(native_links=incoming,
                        dependents=direct + extra)


def scoped_dependents(repo: str, number: int, *,
                      blocked_by, blocking) -> list[int]:
    """The issues a closing frees, for the board router's
    ``dependents(repo, number)`` joint. Not a board read."""
    return read_neighborhood(
        repo, number, blocked_by=blocked_by, blocking=blocking
    ).dependents


def gh_dependency_numbers(repo: str, number: int, relation: str) -> list[int]:
    """One issue's ``blocked_by`` or ``blocking`` list through
    ``gh api``. This is the live neighborhood read. It does
    not list the repo's issues."""
    from .sources_live import _gh_json

    rows = _gh_json([
        f"repos/{repo}/issues/{int(number)}/dependencies/"
        f"{relation}?per_page=100"])
    if isinstance(rows, dict):
        rows = rows.get("items") or rows.get("dependencies") or []
    return _numbers(rows)


def live_scoped_dependents(repo: str, number: int) -> list[int]:
    """``scoped_dependents`` over the live dependency routes."""
    return scoped_dependents(
        repo, number,
        blocked_by=lambda r, n: gh_dependency_numbers(r, n, "blocked_by"),
        blocking=lambda r, n: gh_dependency_numbers(r, n, "blocking"))
