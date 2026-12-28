from __future__ import annotations
from .tables_surfaces import _SURFACE_SEED
from .migrations import ISSUE_CLAIM_VIEW, _COLUMN_ADDITIONS, _DELIVERY_NOTICE_MIGRATION, _DESK_QUEUE_NOTICE_MIGRATION, _DIRECTION_RELAY_FK, _HISTORY_INDEXES, _INDEXES, _LIVE_COLUMN_ENSURES, _OBSERVED_FINISH_NOTICE_MIGRATION, _SURFACE_COLUMN_ADDITIONS, _TWIN_COLUMN_ADDITIONS, _TWIN_COLUMN_ENSURES, _WORKTREE_PHASE_CHECKS
from .ddl import HISTORY_TABLES, TABLE_NAMES, TABLES, _ISSUES_PARENTAGE_FUNCTION, _ISSUES_PARENTAGE_TRIGGER, _PARENTAGE_FUNCTION, _PARENTAGE_TRIGGER, _WORKTREE_JOB_FK, _closing_function, _closing_trigger, _create_table, _create_twin
from .plan import build_plan


#: The launcher's standing, carried onto a schema that
#: already stands (GR #1822): the CREATE form above
#: carries the died standing, its exit-state column, and
#: the pair check for a database stood fresh; a database
#: stood by an earlier build gains them here, in the
#: ensure's own idempotent form — the column added where
#: it stands absent (the twin with it), the standing
#: check widened where its standing definition still
#: names the old set (found by its definition, never by
#: an assumed name), the pair check added where no
#: constraint states it. On a fresh database every one
#: of these stands already true and changes nothing.
_WORKERS_DIED_MIGRATION: tuple[str, ...] = (
    "ALTER TABLE workers ADD COLUMN IF NOT EXISTS exit_state TEXT",
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS exit_state TEXT",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'workers'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%standing = ANY%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%died%' THEN
        EXECUTE format(
            'ALTER TABLE workers DROP CONSTRAINT %I', cname);
        ALTER TABLE workers ADD CONSTRAINT workers_standing_check
            CHECK (standing IN ('open', 'finished', 'died'));
    END IF;
END $$""",
    """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'workers'::regclass AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%exit_state%'
    ) THEN
        ALTER TABLE workers ADD CONSTRAINT workers_exit_state_pair
            CHECK ((standing = 'died') = (exit_state IS NOT NULL));
    END IF;
END $$""",
)


#: The wake surface's discharge kind, carried onto a
#: schema that already stands (GR #1890): the CREATE
#: form above names the kind in the wake table's check
#: for a database stood fresh; a database stood by an
#: earlier build gains it here — the kind check widened
#: where its standing definition still names the old
#: set (found by its definition, never by an assumed
#: name). On a fresh database the widened check already
#: stands and this changes nothing.
_WAKE_KIND_MIGRATION: tuple[str, ...] = (
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%blocker-card%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%grouping-discharged%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries ADD CONSTRAINT wake_entries_kind_check
            CHECK (kind IN ('blocker-card', 'outside-pr',
                'worker-stopped', 'seat-unrefilled',
                'grouping-discharged'));
    END IF;
END $$""",
)


#: The standing-condition kind, carried onto a schema
#: that already stands (GR #1945–#1948, GR #1951), in
#: the wake migration's own form: the kind check
#: widened where its standing definition does not yet
#: name the kind, and the object check widened beside
#: it — a standing-condition row whose occasion is the
#: composition itself carries no object reference,
#: where every other kind carries exactly one. Each
#: check is found by its definition, never by an
#: assumed name; on a fresh database both widened
#: checks already stand and this changes nothing.
_WAKE_CONDITION_MIGRATION: tuple[str, ...] = (
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%blocker-card%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%standing-condition%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries ADD CONSTRAINT wake_entries_kind_check
            CHECK (kind IN ('blocker-card', 'outside-pr',
                'worker-stopped', 'seat-unrefilled',
                'grouping-discharged', 'standing-condition'));
    END IF;
END $$""",
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%num_nonnulls%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%standing-condition%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries
            ADD CONSTRAINT wake_entries_object_check
            CHECK (num_nonnulls(issue_id, pull_request_id,
                worker_id) = 1 OR (kind = 'standing-condition'
                AND num_nonnulls(issue_id, pull_request_id,
                worker_id) <= 1));
    END IF;
END $$""",
)


#: The chains amendment's kinds, carried onto a
#: schema that already stands (GR #2138), in the wake
#: migrations' own form: the kind check widened where
#: its standing definition does not yet name the new
#: kinds — the principal's comment landing and the
#: refused claim. The pushes table itself needs no
#: migration entry: the CREATE form above stands it
#: where it stands absent. On a fresh database the
#: widened check already stands and this changes
#: nothing.
_WAKE_CHAINS_MIGRATION: tuple[str, ...] = (
    """DO $$
DECLARE cname TEXT; cdef TEXT;
BEGIN
    SELECT conname, pg_get_constraintdef(oid) INTO cname, cdef
    FROM pg_constraint
    WHERE conrelid = 'wake_entries'::regclass AND contype = 'c'
      AND pg_get_constraintdef(oid) LIKE '%blocker-card%';
    IF cname IS NOT NULL AND cdef NOT LIKE '%principal-comment%' THEN
        EXECUTE format(
            'ALTER TABLE wake_entries DROP CONSTRAINT %I', cname);
        ALTER TABLE wake_entries ADD CONSTRAINT wake_entries_kind_check
            CHECK (kind IN ('blocker-card', 'outside-pr',
                'worker-stopped', 'seat-unrefilled',
                'grouping-discharged', 'standing-condition',
                'principal-comment', 'claim-refused'));
    END IF;
END $$""",
)


#: The schema's statements, in standing order: the live
#: tables in dependency order, the cross-reference
#: joined, the indexes, the twins with their closing
#: triggers, the standing-database column ensures and
#: the relay flag's reference (GR #1821 — after the
#: twins stand, before their closing functions
#: re-state), the parentage derivation, the claim
#: view, and the carried-forward standings for a schema
#: that already stands (GR #1822's died migration,
#: last). Every statement is an idempotent re-statement
#: — an ensure against a standing schema re-states the
#: current build's form and changes nothing that stands.
SCHEMA_STATEMENTS: tuple[str, ...] = (
    tuple(_create_table(spec) for spec in TABLES)
    + _LIVE_COLUMN_ENSURES
    + (_WORKTREE_PHASE_CHECKS,)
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
    + _WORKERS_DIED_MIGRATION
    + _WAKE_KIND_MIGRATION
    + _WAKE_CONDITION_MIGRATION
    + _WAKE_CHAINS_MIGRATION
    + _OBSERVED_FINISH_NOTICE_MIGRATION
    + _DELIVERY_NOTICE_MIGRATION
    + _DESK_QUEUE_NOTICE_MIGRATION
    + _SURFACE_SEED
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
#: own unlock is never reached.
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
#: statement: the statement aborts, the apply fails
#: in the driver's plain words, and the deployment's
#: next cycle retries. The bound is also the stranded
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
    Every lock wait the apply stands in is bounded
    (``_LOCK_WAIT_BOUND``): a standing holder fails
    the apply inside a minute, in plain words,
    instead of holding it — and the layer behind
    its pending requests — for the holder's life,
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
    try:
        db.execute(_LOCK_WAIT_BOUND)
        db.commit()
        db.execute(_APPLY_LOCK)
        db.commit()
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
                for statement in statements:
                    db.execute(statement)
                db.commit()
                executed += len(statements)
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
            try:
                db.execute(_APPLY_UNLOCK)
                db.commit()
            except Exception:
                pass  # the connection's close releases
                # the lock; the unlock is the tidy form
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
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
