from __future__ import annotations
from .migrations import ISSUE_CLAIM_VIEW, _COLUMN_ADDITIONS, _DIRECTION_RELAY_FK, _HISTORY_INDEXES, _INDEXES, _LIVE_COLUMN_ENSURES, _OBSERVED_FINISH_NOTICE_MIGRATION, _TWIN_COLUMN_ADDITIONS, _TWIN_COLUMN_ENSURES
from .ddl import TABLES, _ISSUES_PARENTAGE_FUNCTION, _ISSUES_PARENTAGE_TRIGGER, _PARENTAGE_FUNCTION, _PARENTAGE_TRIGGER, _WORKTREE_JOB_FK, _closing_function, _closing_trigger, _create_table, _create_twin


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
    + (_WORKTREE_JOB_FK,)
    + _COLUMN_ADDITIONS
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


#: The apply's own lock (GR #2016): a transaction-
#: scoped advisory lock keyed to this schema, taken
#: as the apply's first statement. Two applies racing
#: — the desk's adoption and a twin the deployment's
#: own path fires — met a UniqueViolation on the
#: concurrent creates before this stood; under the
#: lock the second apply waits for the first to
#: commit, then re-states the idempotent set against
#: the standing schema: a no-op, not a violation.
_APPLY_LOCK = (
    "SELECT pg_advisory_xact_lock("
    "hashtext('gameright.domainschema.apply'))"
)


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


def apply_schema(db) -> None:
    """Stand the domain schema on a Postgres connection:
    every statement in :data:`SCHEMA_STATEMENTS`, in
    order, committed as one act — a failure rolls the
    whole standing back, so a database holds the schema
    whole or not at all. The act opens by taking the
    apply's advisory lock (GR #2016), so a concurrent
    twin apply waits and lands as a no-op re-statement
    rather than a violation, and it closes by writing
    the schema's standing record (GR #2048) in the
    same transaction. The connection is the caller's;
    this build stands no store of its own over it."""
    try:
        db.execute(_APPLY_LOCK)
        for statement in SCHEMA_STATEMENTS:
            db.execute(statement)
        db.execute(
            _SCHEMA_STANDING_WRITE,
            (schema_fingerprint(), len(SCHEMA_STATEMENTS)),
        )
        db.commit()
    except Exception:
        try:
            db.rollback()
        except Exception:
            pass  # a lost connection has nothing to roll
            # back; the original failure is the record
        raise
