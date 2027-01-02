from __future__ import annotations
from . import contention
from .tables_surfaces import _OWNER_SEED, _PERSONA_SEED, _SURFACE_SEED, _TYPES_SEED
from .migrations import ISSUE_CLAIM_VIEW, MIGRATION_TAIL, _ASSIGNMENT_STEPS_CHECK, _COLUMN_ADDITIONS, _DIRECTION_RELAY_FK, _HISTORY_INDEXES, _INDEXES, _LIVE_COLUMN_ENSURES, _SURFACE_COLUMN_ADDITIONS, _TWIN_COLUMN_ADDITIONS, _TWIN_COLUMN_ENSURES, _WORKTREE_BENEATH_CHECK, _WORKTREE_PHASE_CHECKS
from .ddl import HISTORY_TABLES, TABLE_NAMES, TABLES, _ISSUES_PARENTAGE_FUNCTION, _ISSUES_PARENTAGE_TRIGGER, _PARENTAGE_FUNCTION, _PARENTAGE_TRIGGER, _WORKTREE_JOB_FK, _closing_function, _closing_trigger, _create_table, _create_twin
from .plan import build_plan




#: The schema's statements, in standing order: the live
#: tables in dependency order, the cross-reference
#: joined, the indexes, the twins with their closing
#: triggers, the standing-database column ensures and
#: the relay flag's reference (GR #1821 — after the
#: twins stand, before their closing functions
#: re-state), the parentage derivation, the claim
#: view, and the carried-forward migrations for a
#: schema that already stands, composed by discovery
#: in their declared landing order (MIGRATION_TAIL,
#: GR #2468), the types seed, the surface seed and
#: the persona seed (GR #2271, slice 2), and the
#: owner identity's seed (GR #3074) last. Every statement
#: is an idempotent re-statement
#: — an ensure against a standing schema re-states the
#: current build's form and changes nothing that stands.
SCHEMA_STATEMENTS: tuple[str, ...] = (
    tuple(_create_table(spec) for spec in TABLES)
    + _LIVE_COLUMN_ENSURES
    + (_WORKTREE_PHASE_CHECKS,)
    + (_WORKTREE_BENEATH_CHECK,)
    + (_ASSIGNMENT_STEPS_CHECK,)
    + (_WORKTREE_JOB_FK,)
    + _COLUMN_ADDITIONS
    + _SURFACE_COLUMN_ADDITIONS
    + _INDEXES
    + tuple(_create_twin(spec) for spec in TABLES if spec["twin"])
    + _TWIN_COLUMN_ADDITIONS
    + _HISTORY_INDEXES
    + _TWIN_COLUMN_ENSURES
    + (_DIRECTION_RELAY_FK,)
    + tuple(_closing_function(spec) for spec in TABLES if spec["twin"])
    + tuple(_closing_trigger(spec) for spec in TABLES if spec["twin"])
    + (_PARENTAGE_FUNCTION, _PARENTAGE_TRIGGER,
       _ISSUES_PARENTAGE_FUNCTION, _ISSUES_PARENTAGE_TRIGGER,
       ISSUE_CLAIM_VIEW)
    + MIGRATION_TAIL
    + _TYPES_SEED
    + _SURFACE_SEED
    + _PERSONA_SEED
    + _OWNER_SEED
)


def schema_fingerprint() -> str:
    """The schema's fingerprint: a hash of the
    statements this build would apply, in their
    standing order. One statement of the value, read
    by both halves of the adoption: the apply writes
    it into the schema's standing record, and the
    read layer's conditions compare the record
    against the fingerprint the deployed code
    carries — agreement is the adoption standing;
    disagreement is a schema amendment landed but
    unadopted (GR #2048)."""
    import hashlib

    digest = hashlib.sha256()
    for statement in SCHEMA_STATEMENTS:
        digest.update(statement.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


#: The apply's own lock (GR #2016): an advisory lock
#: keyed to this schema, held for the apply's whole
#: duration. Two applies racing — the desk's adoption
#: and a twin the deployment's own path fires — met
#: a UniqueViolation on the concurrent creates before
#: this stood; under the lock the second apply waits
#: for the first to finish, then reads the standing
#: record the first wrote and stands down as the
#: record's agreement, a no-op instead of a
#: violation. The lock is session-scoped (GR #2210):
#: the apply commits statement by statement now, in
#: the read layer's act form, so no one transaction
#: spans the apply for a transaction-scoped lock to
#: ride; the session form spans the same ground and
#: releases on the connection's close if the apply's
#: own unlock is never reached. The apply's own unlock
#: is attempted on a rolled-back transaction in every
#: exit path, so the close is the release only where
#: the connection itself is gone (GR #3092).
_APPLY_LOCK = (
    "SELECT pg_advisory_lock("
    "hashtext('gameright.domainschema.apply'))"
)

_APPLY_UNLOCK = (
    "SELECT pg_advisory_unlock("
    "hashtext('gameright.domainschema.apply'))"
)


#: The apply's lock-wait bound (GR #2210, the second
#: diagnosis): every lock wait the apply stands in —
#: the advisory lock's acquisition first — is bounded
#: at a minute, set on the session at the apply's
#: opening and restored at its close. A wait past the
#: bound names a standing holder, not a slow
#: statement: the statement aborts, the refusal lands
#: the holder's record and the apply fails naming it
#: (GR #2867, :mod:`.contention`), and the
#: deployment's next cycle retries. The bound is also
#: the stranded
#: backend's cure: a backend whose client died
#: mid-wait — the deployment's timeout kills the
#: command, and a backend in the lock manager never
#: polls its socket to learn it — wakes at the bound,
#: fails to deliver its error, and exits, releasing
#: the advisory lock instead of holding it past its
#: own death (the form that froze the live layer
#: behind a dead apply, its successor applies queued
#: behind it at the lock, executing nothing).
_LOCK_WAIT_BOUND = "SET lock_timeout = '60s'"

_LOCK_WAIT_RESTORE = "SET lock_timeout = '0'"


#: The standing record's write (GR #2048): the
#: apply's last act in its own transaction — the
#: fingerprint and count of the statements just
#: applied, and the moment — so the record can only
#: ever name a schema that stands whole.
_SCHEMA_STANDING_WRITE = (
    "INSERT INTO schema_standings"
    " (id, statements_hash, statements, applied_at)"
    " VALUES (1, %s, %s, clock_timestamp())"
    " ON CONFLICT (id) DO UPDATE SET"
    " statements_hash = EXCLUDED.statements_hash,"
    " statements = EXCLUDED.statements,"
    " applied_at = EXCLUDED.applied_at"
)


#: The apply's plan (GR #2210): the statements
#: paired with their standing probes, built once
#: from the standing set — see plan.py for the
#: form and its bounds.
_PLAN = build_plan(
    SCHEMA_STATEMENTS,
    direction_relay_fk=_DIRECTION_RELAY_FK,
    worktree_job_fk=_WORKTREE_JOB_FK,
)


def _record_agrees(db) -> bool:
    """Whether the schema already stands in this
    build's form: the adoption's fast path, in two
    reads. The standing record names this build's
    fingerprint, and the object census — every table
    the schema stands, every history twin, and the
    claim view, each of its stated kind — stands
    whole beside it. The record alone is not the
    ground: an object lost under an agreeing record
    (the incident a hand re-adoption is the named
    cure for) must meet the diff, not the fast path,
    so the census is the agreement's second leg.
    Both reads are catalog reads — they take no lock
    on any domain relation — and each closes its own
    transaction before answering. A database where
    the record's table does not stand yet (a fresh
    database, or one stood before GR #2048) agrees
    with nothing and answers False."""
    import psycopg

    try:
        row = db.execute(
            "SELECT statements_hash, statements"
            " FROM schema_standings WHERE id = 1"
        ).fetchone()
    except psycopg.errors.UndefinedTable:
        db.rollback()
        return False
    db.commit()
    if (
        row is None
        or row[0] != schema_fingerprint()
        or row[1] != len(SCHEMA_STATEMENTS)
    ):
        return False
    expected = {name: "r" for name in TABLE_NAMES}
    expected.update({name: "r" for name in HISTORY_TABLES})
    expected["issue_claim"] = "v"
    found = dict(db.execute(
        "SELECT u.n, c.relkind"
        " FROM unnest(%s::text[]) AS u(n)"
        " LEFT JOIN pg_class c ON c.oid = to_regclass(u.n)",
        (list(expected),),
    ).fetchall())
    db.commit()
    return found == expected


def _stands(db, probe: tuple[str, tuple]) -> bool:
    """One plan probe's answer, read in its own
    transaction: the object the probe names stands
    in this build's form."""
    sql, params = probe
    row = db.execute(sql, params).fetchone()
    db.commit()
    return bool(row and row[0])


def apply_schema(db) -> dict:
    """Stand the domain schema on a Postgres
    connection — as a diff (GR #2210), in the read
    layer's act form (GR #1889): the apply opens by
    taking its advisory lock for its whole duration
    (GR #2016), reads the schema's standing record,
    and where the record already names this build's
    fingerprint and the object census stands whole
    beside it the apply stands down at once,
    having taken no lock on any domain relation.
    Where it does not, the apply walks its plan:
    each entry whose probe finds its object standing
    is skipped whole, each entry that runs commits
    before the next begins, and the standing
    record's write closes the apply in its own
    transaction — so the record can only ever name
    a schema that stands whole, exactly as the
    one-transaction form it replaces guaranteed.
    The lock's release stands in the act itself
    (GR #3092): the release path rolls the
    transaction back before it attempts the unlock,
    so a failed apply — its failing statement's
    transaction standing aborted — releases the
    lock before it raises, and a following apply
    never waits on a holder whose act has ended.
    Every lock wait the apply stands in is bounded
    (``_LOCK_WAIT_BOUND``): a standing holder fails
    the apply inside a minute, instead of holding
    it — and the layer behind its pending requests
    — for the holder's life; the refusal itself
    lands the holder's record in
    ``adoption_contentions`` and the failure raised
    names the holder in plain words (GR #2867),
    while a failure leaves the acts before it
    standing and the record at the older form, the
    gap the schema-unadopted condition exists to
    picture. Every statement stays an idempotent
    re-statement, so a later apply's diff resumes
    where a failed one stopped. Returns the apply's
    own account: whether the record already stood
    (``standing``), and how many of the set's
    statements ran and how many the diff skipped.
    The connection is the caller's; this build
    stands no store of its own over it."""
    executed = 0
    skipped = 0
    act = "taking the schema apply's own advisory lock"
    relation = None
    try:
        db.execute(_LOCK_WAIT_BOUND)
        db.commit()
        db.execute(_APPLY_LOCK)
        db.commit()
        act = "reading the schema's standing record"
        try:
            if _record_agrees(db):
                return {
                    "standing": True,
                    "executed": 0,
                    "skipped": len(SCHEMA_STATEMENTS),
                }
            for probe, statements in _PLAN:
                if probe is not None and _stands(db, probe):
                    skipped += len(statements)
                    continue
                opening = next(
                    (line.strip() for line
                     in statements[0].splitlines()
                     if line.strip()), "")
                act = ("applying the statement group"
                       f" opening: {opening}")
                relation = contention.statement_relation(
                    statements[0])
                for statement in statements:
                    db.execute(statement)
                db.commit()
                executed += len(statements)
            act = "writing the schema's standing record"
            relation = "schema_standings"
            db.execute(
                _SCHEMA_STANDING_WRITE,
                (schema_fingerprint(), len(SCHEMA_STATEMENTS)),
            )
            db.commit()
            return {
                "standing": False,
                "executed": executed,
                "skipped": skipped,
            }
        finally:
            # The release stands in the act itself
            # (GR #3092): on the failure path the
            # statement's transaction stands aborted
            # here, and an unlock attempted on it is
            # refused by the server and swallowed
            # below — the lock then rides the
            # connection's close, which a holder of
            # the connection (a test framework's error
            # records, a pool) can postpone past every
            # following apply, each refused at its
            # bound naming the dead act's session as
            # the standing holder. Roll back first —
            # a no-op on the paths where the last act
            # committed — so the unlock executes on a
            # clean transaction in every exit path and
            # the lock is released before the act
            # returns or raises, whatever the failure
            # was. The connection's close remains the
            # release only where the connection itself
            # is gone.
            try:
                db.rollback()
            except Exception:
                pass  # a lost connection has nothing to
                # roll back; its close is the release
            try:
                db.execute(_APPLY_UNLOCK)
                db.commit()
            except Exception:
                pass  # the connection's close releases
                # the lock; the unlock is the tidy form
    except Exception as exc:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        contention.refuse(
            db, exc, leg="schema", act=act,
            relation=relation,
            advisory="gameright.domainschema.apply")
        raise
    finally:
        try:
            db.execute(_LOCK_WAIT_RESTORE)
            db.commit()
        except Exception:
            pass  # the caller's setting stands unrestored
            # only where the connection itself is gone;
            # the session that carries it is over either
            # way
