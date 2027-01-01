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

The enrolment derivation (GR #3074): the desk
declaration now also states each desk's parent and
the parents' modes, and the leg carries that
configuration into the enrolment records and stands
the assignment record on the derived enrolled set,
through :func:`gameright.signal.domainassign.
enrolment.reconcile_desks` — registration and
enrolment kept apart, as the verdict states: a
registered desk derives enrolled from its parent's
standing and mode (or its own opt-in), an excluded
desk stands out under either mode, and a desk the
declaration registers nowhere derives nothing. The
GR #2808 reconcile stands as the form this act
replaced for the assignment entries themselves;
its retirement population and entry acts are the
enrolment reconcile's own, driven by the derived
set instead of the stated list.
"""

from ..domainassign.enrolment import enrolment_for, reconcile_desks
from ..domainassign.record import (
    carry_in, desks_for, record_for,
)


def carry_assignment_record(db, repos, caps=None) -> dict:
    """Stand the assignment record for the deployment's
    declared repositories and return the act's manifest
    (the entries' acts, the relations standing, the
    can_claim count per repository — the derivation
    read back in the act)."""
    return carry_in(db, record_for(repos, caps))


def carry_desk_declaration(db, declaration, parent_modes=None,
                           desk_exclusions=None) -> dict:
    """Stand the deployment's declared desk set on
    the enrolment derivation (GR #3074) and return
    the reconcile manifest (the enrolment carry-in's
    account, the entries' acts, the held-out desks,
    the retirements, the relations standing, the
    can_claim count per named repository — the set's
    state read back in the act). The declaration
    states the desks (``desks``), each desk's parent
    and the parents' modes (``parent_modes``), and
    the exclusions (``desk_exclusions``) beside
    them."""
    return reconcile_desks(
        db, desks_for(declaration),
        enrolment_for(declaration, parent_modes, desk_exclusions))


def render_assignment_manifest(manifest: dict) -> list[str]:
    """The carry-in manifest as the command surface's
    lines: per desk, what the act did and the root it
    stands on; then any retirements; then the
    derivation's read-back — the relations standing and
    the claimable count per repository, the ground the
    consumers read."""
    lines = []
    enrolment = manifest.get("enrolment")
    if enrolment is not None:
        appended = enrolment["appended"]
        lines.append(
            "enrolment records: "
            f"{appended['links']} links, {appended['modes']} modes, "
            f"{appended['opt_ins']} opt-ins, "
            f"{appended['exclusions']} exclusions appended; "
            f"{appended['closed']} closed")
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
    for held in manifest.get("held_out", []):
        if held["act"] == "unregistered":
            lines.append(
                f"{held['desk']}: desk held out — no parent "
                f"stated, so it derives nothing and stands "
                f"no entry")
        else:
            lines.append(
                f"{held['desk']}: desk held out — registered, "
                f"not enrolled; root worker "
                f"{held['root_worker_id']} stands, "
                f"{held['entries_removed']} assignment "
                f"entries removed")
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
