"""The packet route's tree precondition (GR #3038): the route
checks the standing of the tree its own code stands in, and
refuses on it, before anything is built.

The packet reads whatever the coupled checkout carries: run in
the no-install form, its code is the coupled tree's, and a stale
or dirty tree silently freezes the packet — the run advances its
watermarks and reports a frozen world as current. The discipline
that guarded it was the operator's, performed by hand before
every run (verify the tree stands at origin/main, clean, in the
same act); the route now carries the check itself.

The gate stands in the route's handler, ahead of the build, so a
refused run writes nothing and moves no watermark. ``build_packet``
itself carries no gate: its other callers (the report's build,
the suites) stand in trees whose ordinary state is a branch, and
the standing flow runs the packet command first — its watermarks
are the windows every later read stands on.

The tree is the checkout holding the running code, derived from
the running package's own place: ``gameright.core`` standing in
the source layout (``<tree>/packages/<dist>/src/gameright/core``)
names ``<tree>``, and the tree must carry its ``.git`` to be a
checkout at all. A packaged install stands in site-packages,
outside any source layout: no coupled tree holds its code, the
precondition has no object, and the tool section's version-and-lag
is that form's provenance discipline — the run proceeds.

The base is ``origin/main`` as the tree itself records it. The
check reads the tree's standing refs through the shared git
runner and never fetches: a fetch would make a read of the
tree's standing into a change of it. The derivation and the
reads stand behind this module's seams so specimens point them
at fixture checkouts.
"""
from __future__ import annotations

from pathlib import Path

from ..found import _git

_BASE_REF = "origin/main"
_BASE_REF_NAME = "refs/remotes/origin/main"
_GIT_TIMEOUT = 30


def _code_tree() -> Path | None:
    """The checkout holding the running core package, or None.

    This file stands at
    ``<tree>/packages/<dist>/src/gameright/core/statuspacket/`` in
    the source layout; the tree is the ancestor above ``packages/``.
    Any other shape — a packaged install's site-packages above
    all — names no tree.
    """
    parents = Path(__file__).resolve().parents
    # statuspacket, core, gameright, src, <dist>, packages, <tree>
    if len(parents) < 7:
        return None
    if parents[3].name != "src" or parents[5].name != "packages":
        return None
    tree = parents[6]
    return tree if (tree / ".git").exists() else None


def _short(sha: str) -> str:
    return sha[:9] if sha else "(unread)"


def tree_refusal(tree: Path) -> tuple[str, list[str]] | None:
    """(error, lines) where ``tree`` does not stand at its base,
    clean — or None where it stands. Each refusal names the one
    precondition that failed, in plain words, and that nothing
    was written."""
    code, out, _err = _git(
        tree, "rev-parse", "--verify", "--quiet", _BASE_REF_NAME,
        timeout=_GIT_TIMEOUT,
    )
    base = out.strip() if code == 0 else ""
    if not base:
        return "no-base", [
            f"The status packet refuses: the tree its code stands "
            f"in ({tree}) records no {_BASE_REF} ref, so the tree "
            f"cannot be stood at its base. A packet read from an "
            f"unbased tree would report a frozen world as current. "
            f"Fetch or advance the tree so {_BASE_REF} stands "
            f"recorded, and run again. Nothing was written."
        ]
    code, out, _err = _git(tree, "rev-parse", "HEAD", timeout=_GIT_TIMEOUT)
    head = out.strip() if code == 0 else ""
    if head != base:
        return "stale-tree", [
            f"The status packet refuses: the tree its code stands "
            f"in ({tree}) stands at {_short(head)}, not at its base "
            f"{_BASE_REF} ({_short(base)}) — the tree is stale. A "
            f"packet read from it would report a frozen world as "
            f"current. Advance the tree to {_BASE_REF} and run "
            f"again. Nothing was written."
        ]
    code, out, _err = _git(
        tree, "status", "--porcelain", timeout=_GIT_TIMEOUT
    )
    changed = [line for line in out.splitlines() if line.strip()]
    if code != 0 or changed:
        if changed:
            shown = ", ".join(
                line[3:].strip() for line in changed[:5]
            )
            detail = (
                f"{len(changed)} path(s) carry uncommitted changes "
                f"({shown})"
            )
        else:
            detail = "its standing could not be read"
        return "dirty-tree", [
            f"The status packet refuses: the tree its code stands "
            f"in ({tree}) is not clean — {detail}. A packet read "
            f"from it would report a tree that stands nowhere as "
            f"current. Commit or clear the changes and run again. "
            f"Nothing was written."
        ]
    return None


def standing_tree_refusal() -> tuple[str, list[str]] | None:
    """The route's precondition, whole: the refusal the running
    code's tree earns, or None where the run may proceed — the
    tree stands at its base, clean, or no coupled tree holds
    the running code."""
    tree = _code_tree()
    if tree is None:
        return None
    return tree_refusal(tree)
