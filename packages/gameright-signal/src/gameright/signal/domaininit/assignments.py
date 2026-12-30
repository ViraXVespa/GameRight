from __future__ import annotations

"""The assignment record's carry-in (GR #2043): the
initialization leg that stands the desks' entries in
the ``assignments`` table on the domain layer.

The corpus population carries what GitHub holds —
issues, pull requests, the standing documents. The
assignment record stands nowhere on GitHub: it is the
deployment's own declaration (its watched repositories,
and the seat cap it rules for a repository where it
rules one) carried into the domain layer by this leg,
in the same act that initializes the corpus, so a
server stood up by the setup act stands with its
derivations' ground under them — ``issue_claim``,
``standing_relations``, the router's owning-desk join,
and the assignment draw all read this table, and over
an empty table every one of them reads nothing.

The act itself is :func:`gameright.signal.domainassign.
record.carry_in` — idempotent, its manifest the
derivation's read-back. This leg is its initialization
home: it runs once per populate command, over the
deployment's declared repositories whole (the record
is the deployment's, not the run's — a catch-up over
one repository does not shrink the record to it).

The desk declaration (GR #2808): where the deployment
declares its desks directly (``desks`` in its
configuration — the desks are the Author's side chats,
named by their chats, each with the repository it
owns where it owns one), this leg carries the
declaration instead, through
:func:`gameright.signal.domainassign.record.
reconcile_in`: the stated set stands whole, and a desk
standing in the layer that the declaration does not
state is retired in the act. The repository-derived
form above stands as the bootstrap for a deployment
that declares no desks.
"""

from ..domainassign.record import (
    carry_in, desks_for, reconcile_in, record_for,
)


def carry_assignment_record(db, repos, caps=None) -> dict:
    """Stand the assignment record for the deployment's
    declared repositories and return the act's manifest
    (the entries' acts, the relations standing, the
    can_claim count per repository — the derivation
    read back in the act)."""
    return carry_in(db, record_for(repos, caps))


def carry_desk_declaration(db, declaration) -> dict:
    """Stand the deployment's declared desk set whole
    (GR #2808) and return the reconcile manifest (the
    entries' acts, the retirements, the relations
    standing, the can_claim count per named repository
    — the set's state read back in the act)."""
    return reconcile_in(db, desks_for(declaration))


def render_assignment_manifest(manifest: dict) -> list[str]:
    """The carry-in manifest as the command surface's
    lines: per desk, what the act did and the root it
    stands on; then any retirements; then the
    derivation's read-back — the relations standing and
    the claimable count per repository, the ground the
    consumers read."""
    lines = []
    for entry in manifest["entries"]:
        cap = (f"cap {entry['seat_cap']}"
               if entry["seat_cap"] is not None else "no cap stated")
        door = entry["door"] or "every door"
        repo = entry["repo"] or "no repository (unbound)"
        line = (
            f"{entry['desk']}: assignment {entry['act']} — "
            f"root worker {entry['root_worker_id']}, "
            f"{repo}, {door}, {cap}")
        if entry.get("renamed_from"):
            line += f"; renamed from {entry['renamed_from']}"
        if entry.get("bound_name"):
            line += f"; the binding stands under {entry['bound_name']}"
        lines.append(line)
    for retired in manifest.get("retired", []):
        lines.append(
            f"{retired['desk']}: desk retired — "
            f"root worker {retired['root_worker_id']}, "
            f"{retired['entries_removed']} assignment "
            f"entries removed")
    claims = ", ".join(
        f"{repo} {count}" for repo, count
        in manifest["can_claim"].items())
    lines.append(
        f"standing_relations: {manifest['standing_relations']} "
        f"standing for the record's desks; can_claim: {claims}")
    return lines
