from __future__ import annotations
from .ddl import TWINNED


#: The updated_at column's standing-table form
#: (GR #1802): a table stood before the column stood
#: in its spec gains the column by this statement —
#: CREATE TABLE IF NOT EXISTS alone would leave a
#: standing table without the fact the catch-up's
#: watermark reads. Idempotent like every statement
#: here: on a fresh table the spec already carries
#: the column and the statement changes nothing.
_COLUMN_ADDITIONS: tuple[str, ...] = tuple(
    f"ALTER TABLE {name} ADD COLUMN IF NOT EXISTS"
    " updated_at TIMESTAMPTZ"
    for name in ("issues", "pull_requests"))


_TWIN_COLUMN_ADDITIONS: tuple[str, ...] = tuple(
    f"ALTER TABLE {name}_history ADD COLUMN IF NOT EXISTS"
    " updated_at TIMESTAMPTZ"
    for name in ("issues", "pull_requests"))


#: The relay flag's reference, joined after both tables
#: stand, in the same form: the worker row names the
#: entry it stands parked on, the entry names the worker
#: that asked it, and neither table can be created whole
#: first.
_DIRECTION_RELAY_FK = """DO $$
BEGIN
    ALTER TABLE workers
        ADD CONSTRAINT workers_direction_relay_fk
        FOREIGN KEY (direction_relay_id) REFERENCES relay_entries(id);
EXCEPTION
    WHEN duplicate_object THEN NULL;
END;
$$"""


#: The relay flag's column, ensured on a standing
#: database (GR #1821): ``CREATE TABLE IF NOT EXISTS``
#: states a table whole or not at all, so a column
#: joining a table that already stands is carried by
#: idempotent ensures — the live table's standing
#: right after the tables are created (before the
#: flag's index and reference, which name the column),
#: its history twin's after the twins are created and
#: before the twins' closing functions are re-stated
#: over the column. On a fresh database both are
#: no-ops: the column stands from the spec.
_LIVE_COLUMN_ENSURES: tuple[str, ...] = (
    "ALTER TABLE workers"
    " ADD COLUMN IF NOT EXISTS direction_relay_id BIGINT",
    # The status window's moments on a database that
    # already stands (GR #1845). CREATE TABLE IF NOT
    # EXISTS does not add a column to a table that
    # stands, so the ensure carries them. On a fresh
    # database the spec already stated them.
    "ALTER TABLE issues ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE issues ADD COLUMN IF NOT EXISTS closed_at TIMESTAMPTZ",
    "ALTER TABLE issues ADD COLUMN IF NOT EXISTS body TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE pull_requests ADD COLUMN IF NOT EXISTS merged_at TIMESTAMPTZ",
    # Liveness written at observation (GR #2239),
    # on a database that already stands, in the
    # same form: the Monitor's stamp columns on
    # the workers row.
    "ALTER TABLE workers ADD COLUMN IF NOT EXISTS alive BOOLEAN",
    "ALTER TABLE workers ADD COLUMN IF NOT EXISTS last_seen TIMESTAMPTZ",
    # The managed hold's clearance form (GR #2245),
    # on a database that already stands, in the
    # same form: a stop closes only on a clearance
    # the record holds, so the row carries it.
    "ALTER TABLE flag_stops ADD COLUMN IF NOT EXISTS clearance TEXT",
    # The given-word record (GR #2277), in the same
    # form: where the owner's word was given, the
    # clearance records it beside its form — her
    # word is the authority the clearance answers
    # to, not a form of its own.
    "ALTER TABLE flag_stops ADD COLUMN IF NOT EXISTS owner_word TEXT",
    # The failure run's clock (GR #2345), on a
    # database that already stands, in the same
    # form: the cycle standings row carries the
    # moment its standing run of failures began.
    "ALTER TABLE deployment_cycle_standings"
    " ADD COLUMN IF NOT EXISTS failed_since TIMESTAMPTZ",
    # The phase choreography's flags (GR #2361), on a
    # database that already stands, in the same form:
    # a taken worktree_queue row is a job's item, and
    # its course stands on the row — ready, in_use,
    # job_phase. On a fresh database the spec already
    # stated them, checks and all; a standing table
    # gains the columns by these ensures and the
    # checks by the guarded pair in apply's order (a
    # column ensure cannot carry a check onto a table
    # that already stands).
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS ready SMALLINT NOT NULL DEFAULT 0",
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS in_use SMALLINT NOT NULL DEFAULT 0",
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS job_phase BIGINT NOT NULL DEFAULT 0",
    # The declared role (GR #2361, slice 3, the
    # protocol cutting), on a database that already
    # stands, in the same form: a taken worktree_queue
    # row carries the role its standing phase runs
    # under, the name the queue cuts the tree's
    # protocol and skill set to. On a fresh database
    # the spec already stated it. No check joins it:
    # the corpus's declared table judges the name.
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT ''",
)


#: The phase flags' checks on a standing database
#: (GR #2361), in the relay reference's guarded form:
#: the ensure above adds the columns, and a check
#: joins a table that already stands only as a named
#: constraint — guarded, so an ensure against a fresh
#: database (whose spec already carries the checks)
#: changes nothing that stands.
_WORKTREE_PHASE_CHECKS = """DO $$
BEGIN
    ALTER TABLE worktree_queue
        ADD CONSTRAINT worktree_queue_ready_check
        CHECK (ready IN (0, 1));
    ALTER TABLE worktree_queue
        ADD CONSTRAINT worktree_queue_in_use_check
        CHECK (in_use IN (0, 1));
    ALTER TABLE worktree_queue
        ADD CONSTRAINT worktree_queue_job_phase_check
        CHECK (job_phase >= 0);
EXCEPTION
    WHEN duplicate_object THEN NULL;
END;
$$"""


_TWIN_COLUMN_ENSURES: tuple[str, ...] = (
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS direction_relay_id BIGINT",
    "ALTER TABLE issues_history ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE issues_history ADD COLUMN IF NOT EXISTS closed_at TIMESTAMPTZ",
    "ALTER TABLE issues_history"
    " ADD COLUMN IF NOT EXISTS body TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE pull_requests_history"
    " ADD COLUMN IF NOT EXISTS opened_at TIMESTAMPTZ",
    "ALTER TABLE pull_requests_history"
    " ADD COLUMN IF NOT EXISTS merged_at TIMESTAMPTZ",
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS alive BOOLEAN",
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS last_seen TIMESTAMPTZ",
)


_INDEXES: tuple[str, ...] = (
    "CREATE INDEX IF NOT EXISTS issues_claimed_by ON issues(claimed_by)",
    "CREATE INDEX IF NOT EXISTS issues_blocked_by ON issues(blocked_by)",
    "CREATE INDEX IF NOT EXISTS issues_parent_id ON issues(parent_id)",
    "CREATE INDEX IF NOT EXISTS resource_queue_take"
    " ON resource_queue(queue, state, queued_at)",
    "CREATE INDEX IF NOT EXISTS worktree_queue_state"
    " ON worktree_queue(state, prepped_at)",
    "CREATE INDEX IF NOT EXISTS samples_at ON samples(at)",
    "CREATE INDEX IF NOT EXISTS trigger_fires_trigger"
    " ON trigger_fires(trigger_id, fired_at)",
    "CREATE INDEX IF NOT EXISTS reconciler_corrections_kind"
    " ON reconciler_corrections(kind, corrected_at)",
    "CREATE INDEX IF NOT EXISTS relay_entries_open_target"
    " ON relay_entries(target_worker_id) WHERE answered_at IS NULL",
    "CREATE INDEX IF NOT EXISTS relay_entries_from"
    " ON relay_entries(from_worker_id, asked_at)",
    "CREATE INDEX IF NOT EXISTS workers_direction_relay"
    " ON workers(direction_relay_id)"
    " WHERE direction_relay_id IS NOT NULL",
    "CREATE INDEX IF NOT EXISTS assignment_shadow_ungraded"
    " ON assignment_shadow(desk, computed_at)"
    " WHERE grade IS NULL",
    "CREATE INDEX IF NOT EXISTS assignment_shadow_experiment"
    " ON assignment_shadow(experiment, computed_at)",
)


_HISTORY_INDEXES: tuple[str, ...] = tuple(
    f"CREATE INDEX IF NOT EXISTS {name}_history_id_period"
    f" ON {name}_history(id, sys_period)"
    for name in TWINNED
)


#: The derivations' home: claim standing read off the
#: issue row, and claimability derived further through
#: the assignments table — an issue stands can_claim
#: when it is open, unclaimed, and unblocked, carries
#: no posture label (``audit``, ``blind`` — issues
#: #1603/#1607: commissioned-form work, an Audit
#: investigation or a quarantined run, which the
#: assignment act's draw never seats; a commission's
#: own claim is the write side's direct take, which
#: never consults this view), and the
#: assignment relation names its repository (an unbound
#: entry names every repository). Both are expressions
#: over the row and the relation, computed at read: no
#: stored derivation stands beside the row to drift
#: from it. The relation's per-desk half — a desk whose
#: live holds stand at its entry's seat cap takes no
#: more — is a fact about a desk, not about an issue,
#: and is consulted by the assignment act itself
#: (GR #1766), whose statement reads this view.
ISSUE_CLAIM_VIEW = """CREATE OR REPLACE VIEW issue_claim AS
SELECT i.id AS issue_id,
       (i.claimed_by IS NOT NULL) AS is_claimed,
       (i.state = 'open'
        AND i.claimed_by IS NULL
        AND i.blocked_by IS NULL
        AND NOT EXISTS (
            SELECT 1 FROM issue_labels l
            WHERE l.issue_id = i.id
              AND l.label IN ('audit', 'blind')
        )
        AND EXISTS (
            SELECT 1 FROM assignments a
            WHERE a.repository_id IS NULL
               OR a.repository_id = i.repository_id
        )) AS can_claim
FROM issues i"""


#: The observed finish's domain notice (GR #2180), in
#: the presentation trigger's own idiom: a row-level
#: trigger on surface_observations, firing only for
#: the finished kind, carrying the domain channel's
#: stated payload (the table, the row's id, the row's
#: natural name — a key, never the record). The
#: Monitor's sink lands an observed finish with no
#: domain write beside it, and the refill loop stands
#: on the domain channel alone; this trigger is the
#: wake that joins the two, narrow by construction —
#: finishes are rare, and a re-derived finish whose
#: row already stands (the sink's ON CONFLICT) fires
#: no second notice. On a fresh database the trigger
#: stands by this same statement and changes nothing.
_OBSERVED_FINISH_NOTICE_MIGRATION: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION
    domain_observed_finish_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.worker)::text
        || ',"table":"surface_observations"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS domain_observed_finish_notify"
    " ON surface_observations",
    """CREATE TRIGGER domain_observed_finish_notify
AFTER INSERT ON surface_observations
FOR EACH ROW WHEN (NEW.kind = 'finished')
EXECUTE FUNCTION domain_observed_finish_notify()""",
)


#: The desk outbox's domain notice (GR #2256), in the
#: observed-finish trigger's form: a row-level trigger
#: on deliveries, firing for an insert, carrying the
#: domain channel's stated payload. The key is the
#: desk. An acknowledgement is an update and fires no
#: second notice. On a fresh database the trigger
#: stands by this same statement and changes nothing.
_DELIVERY_NOTICE_MIGRATION: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION
    domain_delivery_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.desk)::text
        || ',"table":"deliveries"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS domain_delivery_notify"
    " ON deliveries",
    """CREATE TRIGGER domain_delivery_notify
AFTER INSERT ON deliveries
FOR EACH ROW
EXECUTE FUNCTION domain_delivery_notify()""",
)

#: The desk pull-queue's domain notice (GR #2304), in
#: the delivery trigger's form: a row-level trigger on
#: desk_queue, carrying the domain channel's stated
#: payload. The key is the desk. It fires for an insert
#: and for a state change — a stand, a release, a take,
#: a finish each move the desk's picture, and the
#: feeding driver re-reads the queue on the notice, so
#: no narrower firing is owed. A write that leaves the
#: state standing (the take's re-read is a read, not a
#: write) fires nothing. On a fresh database the
#: trigger stands by this same statement and changes
#: nothing.
_DESK_QUEUE_NOTICE_MIGRATION: tuple[str, ...] = (
    """CREATE OR REPLACE FUNCTION
    domain_desk_queue_notify()
RETURNS trigger AS $$
BEGIN
    PERFORM pg_notify('gameright_domain',
        '{"id":' || NEW.id::text || ',"key":'
        || to_json(NEW.desk)::text
        || ',"table":"desk_queue"}');
    RETURN NULL;
END;
$$ LANGUAGE plpgsql""",
    "DROP TRIGGER IF EXISTS domain_desk_queue_notify"
    " ON desk_queue",
    """CREATE TRIGGER domain_desk_queue_notify
AFTER INSERT OR UPDATE OF state ON desk_queue
FOR EACH ROW
EXECUTE FUNCTION domain_desk_queue_notify()""",
)
