from __future__ import annotations
import importlib
import pkgutil
from ..envelope.refusals import assignment_steps_pattern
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


#: The operator confirmation's column (GR #2406,
#: slice 3): a surfaces table stood before the
#: re-formed enroll act stood gains confirmed_at by
#: this statement, in the same idempotent form — on a
#: fresh table the spec already carries the column
#: and the statement changes nothing. The instance
#: grain's columns (GR #2766) stand in the same form:
#: the type reference, the display name, the device
#: leg's recorded login, and coverage's uptake pair.
_SURFACE_COLUMN_ADDITIONS: tuple[str, ...] = (
    "ALTER TABLE surfaces ADD COLUMN IF NOT EXISTS"
    " confirmed_at TIMESTAMPTZ",
    "ALTER TABLE surfaces ADD COLUMN IF NOT EXISTS"
    " type_id INTEGER",
    "ALTER TABLE surfaces ADD COLUMN IF NOT EXISTS"
    " display_name TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE surfaces ADD COLUMN IF NOT EXISTS"
    " login TEXT",
    "ALTER TABLE surfaces ADD COLUMN IF NOT EXISTS"
    " uptake_bundle_at TIMESTAMPTZ",
    "ALTER TABLE surfaces ADD COLUMN IF NOT EXISTS"
    " uptake_cadence TEXT NOT NULL DEFAULT ''",
    # The revocation stamp (GR #2795), in the same
    # form: a surfaces table stood before the stamp
    # stood gains it here; on a fresh table the spec
    # already carries it and the statement changes
    # nothing.
    "ALTER TABLE surfaces ADD COLUMN IF NOT EXISTS"
    " revoked_at TIMESTAMPTZ",
)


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
    # The worker's standing door (GR #2011), on a
    # database that already stands, in the same
    # form: the door stated on the worker's open
    # lifecycle, carried on its row.
    "ALTER TABLE workers"
    " ADD COLUMN IF NOT EXISTS door TEXT NOT NULL DEFAULT ''",
    # The worker's declared assignment (GR #3026),
    # on a database that already stands, in the
    # same form: the step-set and the routing name
    # stated at seating, carried on the row — the
    # columns by these ensures and the step-set's
    # check by the guarded block in apply's order.
    "ALTER TABLE workers"
    " ADD COLUMN IF NOT EXISTS assignment_steps TEXT",
    "ALTER TABLE workers"
    " ADD COLUMN IF NOT EXISTS assignment_routing TEXT",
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
    # The declared routing (GR #2361, slice 6, the
    # routing variable), on a database that already
    # stands, in the same form: a taken
    # worktree_queue row carries the routing its
    # course runs under, the name the queue derives
    # each phase's worker by. On a fresh database
    # the spec already stated it. No check joins
    # it: the corpus's declared table judges the
    # name. (The routing measure's table is new
    # whole in the spec — the adoption's CREATE
    # TABLE IF NOT EXISTS stands it, and no column
    # ensures are owed for a table that does not
    # yet stand.)
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS routing TEXT NOT NULL DEFAULT ''",
    # The merge-beneath flag and its record on a
    # database that already stands (GR #2361,
    # slice 5): a taken worktree_queue row carries
    # the flag its dispatch declared, the head last
    # pulled beneath the job, and a standing
    # conflict's account. On a fresh database the
    # spec already stated them.
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS merge_beneath SMALLINT NOT NULL DEFAULT 0",
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS beneath_head TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS beneath_conflict TEXT NOT NULL DEFAULT ''",
    # The holding worker's name (GR #2790), on a
    # database that already stands, in the same
    # form: a taken worktree_queue row carries the
    # name of the worker that took it, recorded by
    # the binding whether or not the holder's Job
    # stood to be linked in the act, so the cycle's
    # reap can read the finish from the named
    # worker where no link stands. On a fresh
    # database the spec already stated it. No check
    # joins it: the workers table judges the name.
    "ALTER TABLE worktree_queue"
    " ADD COLUMN IF NOT EXISTS worker TEXT NOT NULL DEFAULT ''",
)


#: The phase flags' checks on a standing database
#: (GR #2361): the ensure above adds the columns,
#: and a check joins a table that already stands
#: only as a named constraint — each guarded by its
#: standing's catalog read, so an ensure against a
#: database whose checks already stand (a fresh
#: database's spec carries them) changes nothing
#: that stands and asks for no lock on the table.
#: The guard's form is the cure's own point
#: (GR #2048, the adoption lock train): the
#: exception-guarded form this replaces took the
#: table's exclusive lock before its duplicate
#: could fire, so an adoption whose checks already
#: stood starved behind the standing readers on
#: the grab that discovered it — the plan's
#: always-run bargain (only a real change asks for
#: a relation's exclusive lock) holds only where
#: the standing is read before the alter, never
#: caught after it.
_WORKTREE_PHASE_CHECKS = """DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'worktree_queue_ready_check'
          AND conrelid = 'worktree_queue'::regclass
    ) THEN
        ALTER TABLE worktree_queue
            ADD CONSTRAINT worktree_queue_ready_check
            CHECK (ready IN (0, 1));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'worktree_queue_in_use_check'
          AND conrelid = 'worktree_queue'::regclass
    ) THEN
        ALTER TABLE worktree_queue
            ADD CONSTRAINT worktree_queue_in_use_check
            CHECK (in_use IN (0, 1));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'worktree_queue_job_phase_check'
          AND conrelid = 'worktree_queue'::regclass
    ) THEN
        ALTER TABLE worktree_queue
            ADD CONSTRAINT worktree_queue_job_phase_check
            CHECK (job_phase >= 0);
    END IF;
END;
$$"""


#: The merge-beneath flag's check on a standing
#: database (GR #2361, slice 5), in its own guarded
#: block: the phase checks' block raises on its
#: first statement where those checks already stand,
#: which would swallow a fourth added there — the
#: flag's check joins by its own guard, so a standing
#: database gains exactly it and a fresh one (whose
#: spec already carries it) changes nothing.
_WORKTREE_BENEATH_CHECK = """DO $$
BEGIN
    ALTER TABLE worktree_queue
        ADD CONSTRAINT worktree_queue_merge_beneath_check
        CHECK (merge_beneath IN (0, 1));
EXCEPTION
    WHEN duplicate_object THEN NULL;
END;
$$"""


#: The assignment step-set's check on a standing
#: database (GR #3026), in its own guarded block,
#: in the phase checks' catalog-read form: a fresh
#: database's spec carries the check, and a
#: standing one gains exactly it. Its pattern is
#: the envelope grammar's one statement, composed
#: (GR #3057) — the ten-letter form, as the spec
#: carries it; a standing database whose check
#: still names the seven letters is restated by
#: the carried-forward tail's own fragment
#: (migrations_assignment_steps), which runs after
#: this block in the apply's standing order.
_ASSIGNMENT_STEPS_CHECK = f"""DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'workers_assignment_steps_check'
          AND conrelid = 'workers'::regclass
    ) THEN
        ALTER TABLE workers
            ADD CONSTRAINT workers_assignment_steps_check
            CHECK (assignment_steps IS NULL OR
                   (assignment_steps <> '' AND
                    assignment_steps ~ '{assignment_steps_pattern()}'));
    END IF;
END;
$$"""


_TWIN_COLUMN_ENSURES: tuple[str, ...] = (
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS direction_relay_id BIGINT",
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS assignment_steps TEXT",
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS assignment_routing TEXT",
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
    "ALTER TABLE workers_history"
    " ADD COLUMN IF NOT EXISTS door TEXT NOT NULL DEFAULT ''",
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
    "CREATE INDEX IF NOT EXISTS host_samples_host_at"
    " ON host_samples(host, at)",
    "CREATE INDEX IF NOT EXISTS serve_access_surface_route_at"
    " ON serve_access(surface, route, at)",
    "CREATE INDEX IF NOT EXISTS surface_enrolments_surface_at"
    " ON surface_enrolments(surface, at)",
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
    # The history window's indexed order (GR #2420,
    # slice 4): the standing views behind the issues
    # and pull-request panels bound their terminal
    # rows by a tail over the terminal stamp, and
    # the bound reads over this order, so the read's
    # cost stands where the tail puts it as the
    # tables keep the epoch.
    "CREATE INDEX IF NOT EXISTS issues_state_closed_at"
    " ON issues(state, closed_at)",
    "CREATE INDEX IF NOT EXISTS pull_requests_state_merged_at"
    " ON pull_requests(state, merged_at)",
    # The standing derivations' access paths (GR #2929):
    # the observations view's per-worker LATERAL top-1
    # scans and the workers stack's per-worker aggregate
    # probes bound columns the schema carried no index
    # on, so every probe stood a sequential scan over
    # its whole table and the composed read paid
    # seconds for derivations whose server cost stands
    # at milliseconds once the probes bind an index.
    # The derivations' shapes do not change; the schema
    # stands the indexes their probes bind, and the
    # read path meets the standard (statement 72) on
    # the schema's own form.
    "CREATE INDEX IF NOT EXISTS surface_observations_worker_kind_occurred"
    " ON surface_observations(worker, kind, occurred_at DESC, id DESC)",
    "CREATE INDEX IF NOT EXISTS work_records_worker_id"
    " ON work_records(worker_id)",
    "CREATE INDEX IF NOT EXISTS pull_requests_worker_id"
    " ON pull_requests(worker_id)",
    "CREATE INDEX IF NOT EXISTS resource_queue_worker_id"
    " ON resource_queue(worker_id)",
    "CREATE INDEX IF NOT EXISTS flag_stops_worker_id"
    " ON flag_stops(worker_id)",
    "CREATE INDEX IF NOT EXISTS workers_parent_id"
    " ON workers(parent_id)",
    # The enrolment derivation's access paths (GR
    # #3074): the standing reads take the latest row
    # per desk and per parent over the enrolment
    # records, and the assets' standing read takes
    # the latest per subject and kind — the indexes
    # their orders bind, in the GR #2929 form.
    "CREATE INDEX IF NOT EXISTS desk_parents_desk_stated"
    " ON desk_parents(desk_name, stated_at DESC, id DESC)",
    "CREATE INDEX IF NOT EXISTS desk_parent_modes_parent_stated"
    " ON desk_parent_modes(parent_surface, stated_at DESC, id DESC)",
    "CREATE INDEX IF NOT EXISTS desk_opt_ins_desk_stated"
    " ON desk_opt_ins(desk_name, stated_at DESC, id DESC)",
    "CREATE INDEX IF NOT EXISTS desk_exclusions_desk_stated"
    " ON desk_exclusions(desk_name, stated_at DESC, id DESC)",
    "CREATE INDEX IF NOT EXISTS identity_assets_subject_kind_fetched"
    " ON identity_assets(subject_key, kind, fetched_at DESC, id DESC)",
    # The livestream periods' one-open invariant (GR
    # #3212, design statement 118): a unique index
    # over the open rows only — at most one period
    # stands open at a moment, enforced at the
    # index, so a second activation is a refused
    # write and no reader ever adjudicates two
    # opens. It is the only index the record
    # carries: the live read's derivation (the open
    # row, the events at or after its start) asks
    # nothing beyond it.
    "CREATE UNIQUE INDEX IF NOT EXISTS livestream_periods_one_open"
    " ON livestream_periods ((1)) WHERE ended_at IS NULL",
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


#: The carried-forward tail's composition
#: (GR #2207's ledger, entry 14; built by GR
#: #2468): discovery at import. Every
#: `migrations_*` module in this package is one
#: landed migration's fragment — its ORDER, the
#: place its landing declared, and its
#: STATEMENTS, the migration's statements
#: verbatim — and the tail composes the
#: fragments in declared landing order. The
#: hand-kept form this replaces appended each
#: migration's tuple in this file or in
#: apply.py and its line in apply.py's
#: composition, so every migration landing
#: re-keyed the composition every schema
#: landing neighbours. A migration landing now
#: births its own module stating the next order
#: and touches nothing here; two fragments
#: declaring one order refuse the import
#: loudly, never silently in the applied
#: schema.
def _discover_tail() -> tuple[str, ...]:
    package = importlib.import_module(__package__)
    found = []
    for info in pkgutil.iter_modules(package.__path__):
        if not info.name.startswith("migrations_"):
            continue
        module = importlib.import_module(
            f".{info.name}", __package__)
        found.append((module.ORDER, module.STATEMENTS))
    return _compose_tail(tuple(found))


def _compose_tail(
        found: tuple[tuple[int, tuple[str, ...]], ...]
        ) -> tuple[str, ...]:
    """The fragments, judged as they compose: two
    fragments declaring one landing order refuse
    the import loudly — a misdeclared fragment
    fails at the composition, never silently in
    the applied schema."""
    orders = [order for order, _stmts in found]
    if len(set(orders)) != len(orders):
        raise ValueError(
            "two carried-forward migrations declare "
            f"the same landing order: {sorted(orders)}")
    return tuple(
        statement
        for _order, statements in sorted(found)
        for statement in statements)


#: Every carried-forward migration's statements,
#: in landing order — the tail SCHEMA_STATEMENTS
#: applies after the standing ensures.
MIGRATION_TAIL: tuple[str, ...] = _discover_tail()
