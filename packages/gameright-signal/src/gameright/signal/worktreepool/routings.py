"""The routing variable (GR #2361, slice 6 of the
worktree queue's full form): the phase-to-worker
assignment as a named variable, as the design
states it — the GUIPD steps grouped or split
across workers in any combination a job's
configuration declares, a phase boundary standing
wherever the routing puts a worker's edge, and the
queue prepping, cutting, and cleaning for the
steps that worker carries. The worked example of
the design's form piece — Gather separate, UIP
combined, Document separate — stands as one
declared routing, not the shape.

The declarations stand in the corpus's own
declared-configuration home beside the cutting's:
the taken tree's ``design/routes.yaml``, its
``worktree_routings`` section — a routing's name
mapped to its workers in declaration order, each
worker keyed by the role it runs under (a role the
``worktree_roles`` table declares, the name the
queue cuts to) and mapped to the steps it carries,
the protocol's own step names. The derivation
reads the tree's own copy through the house's
routes reader (``gameright.core.found.parse_routes``,
the reader the cut derives by), so the declaration
travels with the repo and the routing a tree is
served is the routing its own corpus declares.

The derivation judges before anything is served:
a routing the tree's corpus does not declare, a
worker carrying no steps, or a worker whose role
the corpus's roles table does not declare is a
refusal in plain words, and no partial service
stands — the caller (the dispatch's take, the
cycle's prep turn) names the refusal on its own
record and the tree stands as it stood.
"""

from __future__ import annotations

from pathlib import Path

from gameright.core.found import parse_routes

from .cuts import declared_roles

__all__ = [
    "RoutingRefusal", "declared_routings",
    "role_at_phase", "routing_workers",
]


class RoutingRefusal(RuntimeError):
    """A routing refused, in plain words: the
    routing the tree's corpus does not declare, the
    worker carrying no steps, or the worker whose
    role the corpus's roles table does not
    declare."""


def declared_routings(tree) -> dict:
    """The routing table a tree's corpus declares:
    its ``design/routes.yaml``'s ``worktree_routings``
    section, routing name → its workers as they
    stand. A tree carrying no routes file, or a
    routes file carrying no section, declares no
    routings — the empty table, which every routing
    is undeclared against."""
    routes = Path(tree) / "design" / "routes.yaml"
    if not routes.is_file():
        return {}
    data = parse_routes(routes.read_text(encoding="utf-8"))
    section = data.get("worktree_routings")
    if not isinstance(section, dict):
        return {}
    return section


def routing_workers(tree, routing: str) -> list:
    """The routing's workers in declaration order —
    (role, the steps it carries) pairs — derived
    from the tree's declared table and verified
    whole: the routing stands declared, every
    worker carries at least one step, and every
    worker's role stands declared in the tree's
    ``worktree_roles`` (the roles the queue cuts
    to). Any defect refuses in plain words and
    nothing is derived. The derivation judges; it
    serves nothing."""
    routings = declared_routings(tree)
    if routing not in routings:
        named = ", ".join(sorted(routings)) or "none"
        raise RoutingRefusal(
            f"the tree's corpus declares no routing "
            f"{routing!r}: design/routes.yaml's "
            f"worktree_routings names {named}")
    declared = routings[routing]
    if not isinstance(declared, dict) or not declared:
        raise RoutingRefusal(
            f"the routing {routing!r}'s declaration is "
            f"not a mapping of workers to their steps "
            f"standing in design/routes.yaml: the "
            f"routing is the declared grouping, read "
            f"as it stands")
    roles = declared_roles(tree)
    workers: list = []
    for role, steps in declared.items():
        if role not in roles:
            raise RoutingRefusal(
                f"the routing {routing!r} puts a worker "
                f"under the role {role!r}, which the "
                f"tree's corpus declares no cut for: "
                f"design/routes.yaml's worktree_roles "
                f"names {', '.join(sorted(roles)) or 'none'}")
        if not isinstance(steps, list) or not steps \
                or not all(isinstance(step, str) and step
                           for step in steps):
            raise RoutingRefusal(
                f"the routing {routing!r}'s worker under "
                f"the role {role!r} carries no steps: a "
                f"worker stands in a routing by the "
                f"steps it carries, named in "
                f"design/routes.yaml's worktree_routings")
        workers.append((str(role), [str(step) for step in steps]))
    return workers


def role_at_phase(workers: list, job_phase: int):
    """The role of the worker whose step run
    contains ``job_phase``: the workers' steps
    flattened in declaration order, the phase
    naming the step the job stands at, the worker
    whose run contains that step the phase's
    worker. Past the routing's last step no worker
    stands — None, the course at its end."""
    place = 0
    for role, steps in workers:
        if place <= job_phase < place + len(steps):
            return role
        place += len(steps)
    return None
