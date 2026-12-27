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
"""

from ..domainassign.record import carry_in, record_for


def carry_assignment_record(db, repos, caps=None) -> dict:
    """Stand the assignment record for the deployment's
    declared repositories and return the act's manifest
    (the entries' acts, the relations standing, the
    can_claim count per repository — the derivation
    read back in the act)."""
    return carry_in(db, record_for(repos, caps))


def render_assignment_manifest(manifest: dict) -> list[str]:
    """The carry-in manifest as the command surface's
    lines: per desk, what the act did and the root it
    stands on; then the derivation's read-back — the
    relations standing and the claimable count per
    repository, the ground the consumers read."""
    lines = []
    for entry in manifest["entries"]:
        cap = (f"cap {entry['seat_cap']}"
               if entry["seat_cap"] is not None else "no cap stated")
        door = entry["door"] or "every door"
        lines.append(
            f"{entry['desk']}: assignment {entry['act']} — "
            f"root worker {entry['root_worker_id']}, "
            f"{entry['repo']}, {door}, {cap}")
    claims = ", ".join(
        f"{repo} {count}" for repo, count
        in manifest["can_claim"].items())
    lines.append(
        f"standing_relations: {manifest['standing_relations']} "
        f"standing for the record's desks; can_claim: {claims}")
    return lines
