from __future__ import annotations

"""**A user's interactions, landed** (GR #3039, the
SQL Design desk's ruled form): the write side's
carriage of one observed interaction of a user's —
the Author's own supply first — into
``user_interactions``, the record's own table.

The landing is a form of its own, never the domain
sink's: the sink's transaction couples a movement to
standing a worker row up and stamping its liveness,
and a user's interaction landed through it would
mint the user as a worker — the exact shape the
design refuses (statement 82: the owner is a user
presence, never a desk or a worker, never enumerated
as a chain value). This landing writes the
interactions record and touches ``workers`` never:
no worker row is stood up and no liveness stamp is
written, ever.

The subject is stated at the write as data, by
reference: the recorded identity's registry key —
the owner identity record in the surfaces registry's
keyspace (GR #3074's gate). The landing validates at
ingress that the stated subject is a user-kind
identity and refuses otherwise: that refusal *is*
the ingress conformance (statement 103) — a landing
that would mint a worker refuses at the boundary,
not downstream. The interaction's own identity, as
its source states it, dedupes the write, scoped by
source: a re-landed interaction writes nothing
twice and returns no writes, in the layer's
idempotent-by-natural-key discipline.

No content lands: the row carries the act's
metadata — whose, on which surface, in which desk
(NULL where the act stood in none), at the moment
its source states, through which driver — and the
interaction's body stays in its own record."""


#: The registry kind a user identity stands under:
#: the kind's name in the surface types table, the
#: word the design's own record uses for the species
#: (a user presence, statement 82; the standing view
#: over this record is standing_user_presence). A
#: subject whose registry row carries any other kind
#: — a surface, a persona, a deployment — is not a
#: user, and the landing refuses it.
USER_KIND = "user"


class SubjectRefused(ValueError):
    """The stated subject is not a user-kind identity
    in the registry: unknown to it, or standing under
    another kind. The landing refuses whole — nothing
    is written and no worker is minted."""


class UserInteractionWrites:
    def user_interaction(self, subject: str, surface: str,
                         desk: str | None, acted_at,
                         source: str,
                         source_ref: str) -> list[str]:
        """One observed interaction of a user's,
        landed: the subject validated as a user-kind
        identity at ingress, the row written under
        the interaction's own identity, and the
        domain channel noticed with the row's key —
        in the act's one transaction. A re-landing of
        an interaction that already stands writes
        nothing and returns no writes."""

        def act() -> list[str]:
            row = self.db.execute(
                "SELECT types.name FROM surfaces"
                " JOIN surface_types types"
                "   ON types.id = surfaces.type_id"
                " WHERE surfaces.key = %s",
                (subject,)).fetchone()
            if row is None:
                raise SubjectRefused(
                    f"the stated subject {subject!r} stands"
                    " nowhere in the registry — the landing"
                    " states a recorded identity, by"
                    " reference, or it does not land")
            if row[0] != USER_KIND:
                raise SubjectRefused(
                    f"the stated subject {subject!r} stands"
                    f" in the registry as kind {row[0]!r},"
                    " not a user — a landing that would"
                    " mint a worker refuses at ingress")
            landed = self.db.execute(
                "INSERT INTO user_interactions"
                " (subject, surface, desk, acted_at,"
                "  source, source_ref)"
                " VALUES (%s, %s, %s, %s, %s, %s)"
                " ON CONFLICT (source, source_ref)"
                " DO NOTHING RETURNING id",
                (subject, surface, desk, acted_at,
                 source, source_ref)).fetchone()
            if landed is None:
                return []
            self._note("user_interactions", landed[0],
                       subject)
            return ["user_interactions"]

        return self._transact(act)
