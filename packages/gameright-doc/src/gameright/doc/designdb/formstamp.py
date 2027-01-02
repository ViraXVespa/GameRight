"""The form stamp (GR #3165): a schema's own record of the
form its last completed apply stood up, and the apply form
that reads it — the apply stands down when the schema's
standing form already stands.

Every design-database act used to re-establish its
schema's form whole: the full DDL apply (48 specs in the
design schema) inside the act's transaction, AccessExclusive
locks across the schema's relations in stated order, on
every act. Concurrent acts convoyed behind each other's
applies, and twice formed lock cycles the deadlock
detector settled by aborting one act whole (GR #3161).
The bounded retry that landing carries answers the
victim's loss; this module answers the convoy's cost and
the cycle's existence.

The apply's purpose on every act is a guarantee — the
schema stands in its stated form before the act proceeds —
and between schema changes that guarantee is identical for
every act. It can be checked for the price of plain reads
instead of re-established for the price of the DDL:

- The apply computes a digest of its stated specs — the
  same SPECS (and migrations) it would execute, no second
  description of the form.
- A form stamp stands in the schema's own meta home —
  ``<schema>.schema_form``, one row — recording the digest
  of the last completed apply, written in that apply's own
  transaction: an aborted apply never stamps a form it did
  not finish standing up.
- An act whose specs' digest matches the recorded stamp
  skips the DDL whole and proceeds: the check is plain
  reads — the stamp's standing, then its digest — no DDL
  statement runs and no DDL lock is taken.
- A mismatch — or no stamp standing, a schema never
  applied under this form — runs the full apply and
  restamps, in the same transaction as ever.

The stamp certifies the form the last completed apply
stood up. A change to the schema made outside the apply —
a hand-run DDL act — stands outside the record the stamp
keeps, as a hand-edited render stands outside the render's
record; the sanctioned way the form changes is a specs
edit, and a specs edit changes the digest. Deleting the
stamp row forces the next act's full apply.

The apply's lock posture (GR #3165's stated decision): the
whole apply act — the check reads and, on a transition,
the DDL — runs under a bounded lock wait (``LOCK_TIMEOUT``
below), and the posture is released before the apply
returns, so the act beyond the apply runs under the
server's own default. A lock wait that outlives the bound
aborts the transaction whole (SQLSTATE 55P03), a class
that can arise only where a lock timeout stands — and the
only lock timeout in these transactions is this one — so
the handlers' bounded retry reads it as the whole-
transaction abort it is. The ground: the deadlock
detector already arbitrates true cycles in about a
second; the bound arbitrates the holder that never
finishes — a session standing idle in transaction across
a schema act, the shape GR #3146's course met on its own
cluster — converting an unbounded silent wait into a
retryable abort and, after the retry's bound, a named
failure. Thirty seconds sits above the quiet apply's
whole measured span (ten seconds over the tunnel,
GR #3161) and the Document worker's read cycle, and
below the worst measured convoy span (fifty-five
seconds), so an ordinary one-deep convoy costs at most
one retry.
"""
from __future__ import annotations

import hashlib

#: The apply's bounded lock wait, stated once: the
#: module's head carries the decision and its ground.
LOCK_TIMEOUT = "30s"


def form_digest(specs, migrations=()) -> str:
    """The digest of a schema's stated form: its specs and
    migrations, in their stated order, each framed by a
    separator a statement's own text cannot supply, so a
    repartitioned tuple cannot alias another tuple's
    digest. A text-only edit to any spec changes the
    digest — that costs one full apply and a restamp,
    stated harmless in the verdict this module lands."""
    digest = hashlib.sha256()
    for statement in (*specs, *migrations):
        digest.update(statement.encode("utf-8"))
        digest.update(b"\x00")
    return digest.hexdigest()


def apply_form(conn, schema: str, specs, migrations=()) -> bool:
    """Stand ``schema`` in its stated form, or read that it
    already stands — the shared apply path both designdb
    schema modules ride.

    Returns True where the DDL ran (a transition: no stamp
    stood, or the stamp named another form) and False
    where the apply stood down on the stamp's word. The
    caller owns the transaction: the stamp is written in
    the apply's own transaction, so an apply the server
    aborts whole leaves the stamp naming the form that
    actually stands.
    """
    digest = form_digest(specs, migrations)
    stamp = f"{schema}.schema_form"
    with conn.cursor() as cur:
        cur.execute(
            "SELECT set_config('lock_timeout', %s, true)",
            (LOCK_TIMEOUT,),
        )
        try:
            cur.execute("SELECT to_regclass(%s)", (stamp,))
            stands = cur.fetchone()[0] is not None
            if stands:
                cur.execute(
                    f"SELECT digest FROM {stamp} WHERE id = 1"
                )
                row = cur.fetchone()
                if row is not None and row[0] == digest:
                    return False
            for spec in specs:
                cur.execute(spec)
            for migration in migrations:
                cur.execute(migration)
            cur.execute(
                f"INSERT INTO {stamp} (id, digest, applied_at)"
                " VALUES (1, %s, now())"
                " ON CONFLICT (id) DO UPDATE"
                " SET digest = EXCLUDED.digest,"
                " applied_at = EXCLUDED.applied_at",
                (digest,),
            )
            return True
        finally:
            # The posture is the apply's alone: released
            # before the apply returns, on the stood-down
            # path and the transition alike. Where the
            # transaction itself has aborted, the posture
            # dies with it and this release has nothing to
            # run on — that silence is the transaction's
            # own state, not a failure of the release.
            try:
                cur.execute(
                    "SELECT set_config('lock_timeout', '0', true)"
                )
            except Exception:
                pass
