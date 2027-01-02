"""The State schema (GR #3068, Course 4 step 1 under GR #3067):
the state of things as typed rows in a ``state`` schema beside
``design`` in the same database (statement 114), where the state
of things is computable from records — State's view is the
derivation read at the asking, nothing stored as a composed copy,
no hand writing what a derivation states (statement 113). The
SQL Design desk's verdict on the first form stands Beautiful in
the ruled form, all six questions settled (GR #3068, comment
8288416062).

The form follows the design schema's own discipline
(``gameright.doc.designdb.schema``): the tables are stated whole
as ``CREATE TABLE IF NOT EXISTS`` specs, and the apply act runs
the specs and nothing else. No State table carries a level or
owner column (settled at the gate): statement 134's fields are
the protocol family's data, referenced by foreign key where a
State view joins them, never restated; the schema home carries
the instance (statement 133) — a State row's project is the
database it stands in.

The schema's own tables stand in this schema, every spec
qualified with it. The one stated exception is a read: the
divergence derivation's step grain (GR #3071) joins the design
schema's protocol rows to the signal layer's worker record
where they stand — one database under the three schemas, the
comparison read in place, never a population crossed into
State to be compared (the SQL Design desk's verdict on
GR #3071's Q2: a crossing would be the ferry's species, and a
second statement of the layer's fact).

The schema carries six homes:

- The firing record (GR #2025's authored file, retired by this
  landing): ``firing_records`` carries the census act itself as
  data — the anchor, the window, the rules' identity, the
  stated totals the population must reconcile to or refuse, and
  the derivation's stated sources. ``firing_classifications``
  carries the population at test grain whole — one row per
  (suite, test id), its class a checked value ((a) true catch /
  (b) environmental only / (c) never fired / unreached), its
  family a column, the appendix's evidence typed beside it:
  firing count and first run for the fired classes, the
  exception text and follow-fix commit for (a) with its touched
  files as ``firing_fix_files`` rows, the reason vocabulary for
  (b) as ``firing_classification_reasons`` rows, and the
  hand-adjudication marker with its ground for the six. Class
  (c) is the record's own rule executed — a standing test in
  neither appendix list — derived by the population from the
  anchor's loader enumeration, reconciled against the file's
  per-family counts or refused. The 367 ids that fired in the
  window but do not stand at the anchor stand in
  ``firing_outside`` under their own standing — ids and firing
  counts, no class: class is a property of the classified
  population, and the outside set is precisely what was not
  classified. A restatement (a future census act at a new
  anchor) appends a new record row and its classifications
  under it; no row is updated in place — the record is authored,
  and the authored discipline is append-only. Standings stand
  as views over the current record, read at the asking.

- The benchmark results (the six JSONL files, retired by this
  landing; the runner writes rows from this landing on):
  ``benchmark_results`` carries the typed spine at run grain —
  one row per recorded run, append-only, a run's row a
  measurement that never changes — kind checked against the
  standing kinds, the token figures as their own nullable
  columns (input, output, cached, reasoning, total: distinct
  kinds under GR #3059's discipline, an unstated kind reading
  null, never zero), graded counts where stated, and the row's
  provenance (its source file, and its line where the
  population crossed it from the file). Each kind's detail
  types into its own child table, carrying the detail's stated
  fields as the specimens show them — the flow pipeline's
  stages and quality, the pack modifications and interactions,
  the drain's bleed, the prove correctness and coverage with
  its missed list, the run record's environment and its attach
  evidence typed field by field (the evidence's call arguments
  as key/value rows, its surface roots as rows), the skill and
  coverage details. No detail takes a jsonb home. Standings
  over the rows — per kind, per arm, latest per subject —
  stand as views.

- The editable areas (GR #3069): ``editable_areas`` is the
  in-flight population's home (statement 113) — one row per
  area, keyed by the code-map row's slug (the area identity,
  statements 64 and 115), carrying the area's current
  account as one text body, rewritten in place as the work
  restates it, the last-write moment stamped by the write
  act standing as the as-of source. Present-tense by kind:
  no revision history stands beside the row — an area's
  past text is past-tense matter, whose home is git and the
  archive. No population crosses into it: the table stands
  empty at its landing and fills from real work, written
  only through the standing route (``stateareas``), which
  validates at the write that the slug names a code-map row
  standing. A write on it fires the state notice (the
  notices record below, GR #3072): the trigger stands on
  the table, not on any route, so the firing is every
  writer's, as the design schema's pair stands on its
  write faces.

- The working state (GR #3070): ``working_courses`` carries
  a course's own row — its stated key, its title, its
  standing (standing / parked / closed), the successor's
  key where a closure carries work into a named successor,
  and the write act's stamps — and ``working_items``
  carries the course's working list: one row per item, its
  section named exactly as the list states it (a text
  column; the list's own present-tense grouping, no sections
  table), its ordinal within the section, its account as
  one markdown body whole (its references stand in its
  prose, unparsed), its standing (open / completed / struck
  / carried — carried from the start, restated as the work
  moves), the successor's key on a carried item, and the
  write act's stamp. Present-tense by kind: a course's rows
  retire with it — the closure (``stateworking``) resolves
  every item still open in its own act, a carried item
  written under the successor before the closing course's
  rows are deleted, and the closure's account stands on the
  course's own record, where past-tense matter homes
  (statement 113). The first population is the Course
  Correction Plan's working list, crossed whole from its
  files (retired by this landing) with the course row
  stating the plan's standing: parked. A write on the
  working state's faces fires the course notice
  (GR #3147): the course-keyed species of statement
  112's travel, on its own channel
  (``gameright_course``), through this schema's one
  recording function into this record — the firing
  stands in the write faces (``stateworking``), not on
  these tables, so no trigger stands on them: the face
  knows the old and new standings, and the firing set
  is the plan-advancing transitions stated
  mechanically (a course row created; an item created;
  an item's standing changed; the closure — whose
  firing stands in the closure act's own transaction
  before the retirement, its payload carrying the
  course key and the successor key both, the family's
  one bounded exception). A restatement changing
  neither the set nor any standing fires nothing. The
  state notice's area keying stands untouched: a
  working-state write fires nothing on
  ``gameright_state``, and the species travel apart.

- The divergence derivation (GR #3071): two standings
  views, one family, read at the asking — no table, no
  stored copy, no notice trigger. ``area_divergences``
  states, at area grain, where State's account of an area
  and Design's record of it disagree in the typed facts
  that stand: ``design-moved-after-state`` (the current
  code-map row's version, or a statement on the row's own
  piece, stands created after the area account's last
  write) and ``state-without-design`` (an account stands
  for an area whose current row stands retired). Each row
  carries both sides' typed standings and moments and the
  ground stated in words, derived with the row; an area
  with no row reads current — the negative is the
  derivation's answer, stated through the read face
  (``stateview``), never a missing row's silence. The
  vocabulary is built from exactly the typed facts that
  stand per area and claims no third: no hand-stated
  divergence stands beside the derivation — it is the
  whole of the currency question (statement 113), and a
  stated row would be a second currency apparatus,
  freezing a judgment past its truth. ``step_divergences``
  is statement 121's comparison at step grain, read in
  place: the design schema's stated routing steps against
  the layer's worker record, one row per (stated job,
  step) where the two disagree, in statement 121's own
  terms — a required step unrecorded (the job's standing
  defective), an expected step unrecorded (a deviation
  stated, not a defect), a stated step the routing does
  not state (stated as data, neither). Jobs whose routing
  is stated as data are its only subject: where no routing
  is stated, the derivation states nothing — the absence
  of a stated pattern is not a divergence. The composed
  view itself is a read face (``stateview``), not a view:
  one of its legs is the working state naming an area, a
  prose naming the design refuses to parse, and a SQL view
  encoding it as a text match would stand in the schema
  as a pretended join.

- The notices record (GR #3072; statement 112's end form):
  this schema's own record of its notices, in the design
  record's exact form (GR #3027's discipline: capture at
  the firing, in the firing's own transaction, one
  recording function per schema, each schema its own
  record). ``notices`` carries the rows; ``record_notice``
  writes the row and fires ``pg_notify`` in the firing's
  own transaction, the moment stamped by the write with
  clock_timestamp(). The one firing stood in this form is
  the state notice: a row-level trigger on
  ``editable_areas`` — AFTER INSERT OR UPDATE, the face
  being an upsert, so the insert and the in-place
  restatement are the one act the notice carries — fires
  on ``gameright_state`` through the recording function,
  its payload a key, never the record: the area's slug,
  and nothing else. A state write never fires the design
  channel: the species travel apart, as statement 112
  settles, and the design subscription carries design
  changes only. No other State face fires on this
  channel — the working state's faces carry no area
  key (their own course-keyed firing stands in the
  faces themselves, GR #3147, on ``gameright_course``
  through this same record), the populations are
  machine acts whose standings are derivations, and the
  divergence derivation writes nothing, a derivation
  being no write for a trigger to stand on. No consumer
  stands on the channel in this form: the notice stands
  as travel, and scoping wakes off it is Course 5's work
  (GR #3073); the record joins the page's composed
  stream in the page's own course. Retention is seven
  days, as the design and layer records stand, pruned by
  the deployment's standing course — the layer's prune
  names this record in its set from this landing.
"""
from __future__ import annotations

from . import formstamp

#: The schema this module owns. The tables stand in it,
#: every spec qualified with it; the derivation views at
#: the foot of the specs read across to the design schema
#: and the layer's worker record by their standing names,
#: read in place (GR #3071, the verdict on Q2).
SCHEMA = "state"

#: The firing record's classification vocabulary: (a) fired,
#: true catch; (b) fired, environmental only; (c) never fired;
#: unreached — the board's runner never starts the test. The
#: classifications table's CHECK states the same set. The
#: outside-population set carries no class value: it stands in
#: its own table, under its own standing.
FIRING_CLASSES: tuple[str, ...] = ("a", "b", "c", "unreached")

#: The benchmark results' standing kinds, as the six retired
#: files state them: the results table's CHECK states the same
#: set, and the write face refuses a kind outside it in plain
#: words before the schema's backstop speaks.
BENCHMARK_KINDS: tuple[str, ...] = (
    "setup",
    "run",
    "flow-run",
    "pack-run",
    "pack-drain",
    "prove-setup-run",
    "skill-run",
    "skill-coverage",
)

#: The working courses' standing vocabulary: a course
#: stands, stands parked, or stands closed (its rows
#: retiring in the closure act — a closed course's row
#: itself is deleted, so the value names the act's target
#: standing on the write face, never a row read back). The
#: tables' CHECK states the same set.
COURSE_STANDINGS: tuple[str, ...] = ("standing", "parked", "closed")

#: The working items' standing vocabulary: the standing
#: state (open) and the card's three retirements
#: (completed / struck / carried). The table's CHECK
#: states the same set, and the write face refuses a
#: standing outside it in plain words before the schema's
#: backstop speaks.
ITEM_STANDINGS: tuple[str, ...] = (
    "open", "completed", "struck", "carried",
)

#: The retirements a closure disposition may name: an item
#: still open at closure is resolved one of these ways.
ITEM_DISPOSITIONS: tuple[str, ...] = (
    "completed", "struck", "carried",
)

#: The area derivation's divergence vocabulary (GR #3071):
#: the two typed disagreements that stand per area, and no
#: third — a divergence the typed facts do not carry is not
#: stated, and an area with no row reads current. The
#: area_divergences view states the same set in its rows'
#: kind column.
AREA_DIVERGENCE_KINDS: tuple[str, ...] = (
    "design-moved-after-state", "state-without-design",
)

#: The step derivation's divergence vocabulary (GR #3071;
#: statement 121's own terms): a required step with no
#: actual record (the job's standing defective), an expected
#: step with no actual record (a deviation stated, not a
#: defect), and an actual step the routing does not state
#: (stated as data, neither). The step_divergences view
#: states the same set in its rows' kind column.
STEP_DIVERGENCE_KINDS: tuple[str, ...] = (
    "required-step-unrecorded",
    "expected-step-unrecorded",
    "step-unstated-by-routing",
)

SPECS: tuple[str, ...] = (
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}",
    # The form stamp's home (GR #3165): one row, keyed by
    # the constant, carrying the digest of the last
    # completed apply's stated form and the moment it
    # landed — this schema's own stamp, as the design
    # schema carries its own. The apply reads it before
    # anything else and writes it last, in its own
    # transaction — see ``formstamp``.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.schema_form (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        digest TEXT NOT NULL,
        applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    # The firing record: the census act as data.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.firing_records (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        anchor TEXT NOT NULL,
        window_start TIMESTAMPTZ,
        window_end TIMESTAMPTZ,
        runs_read INT NOT NULL,
        runs_failed INT NOT NULL,
        mass_runs INT,
        enumerated_occurrences INT NOT NULL,
        enumerated_distinct INT NOT NULL,
        board_reached INT,
        stated_a INT NOT NULL,
        stated_b INT NOT NULL,
        stated_c INT NOT NULL,
        stated_unreached INT NOT NULL,
        outside_ids INT NOT NULL,
        outside_firings INT NOT NULL,
        rules_identity TEXT NOT NULL,
        sources TEXT NOT NULL,
        recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.firing_classifications (
        record_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.firing_records(id),
        suite TEXT NOT NULL,
        test_id TEXT NOT NULL,
        family TEXT NOT NULL,
        class TEXT NOT NULL CHECK (class IN
            ('a', 'b', 'c', 'unreached')),
        firings INT,
        first_run_id TEXT,
        first_run_date DATE,
        exception_text TEXT,
        fix_commit TEXT,
        hand_adjudicated BOOLEAN NOT NULL DEFAULT FALSE,
        adjudication TEXT,
        PRIMARY KEY (record_id, suite, test_id)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.firing_classification_reasons (
        record_id BIGINT NOT NULL,
        suite TEXT NOT NULL,
        test_id TEXT NOT NULL,
        reason TEXT NOT NULL,
        ordinal INT NOT NULL,
        PRIMARY KEY (record_id, suite, test_id, ordinal),
        FOREIGN KEY (record_id, suite, test_id)
            REFERENCES {SCHEMA}.firing_classifications
                (record_id, suite, test_id)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.firing_fix_files (
        record_id BIGINT NOT NULL,
        suite TEXT NOT NULL,
        test_id TEXT NOT NULL,
        path TEXT NOT NULL,
        ordinal INT NOT NULL,
        PRIMARY KEY (record_id, suite, test_id, ordinal),
        FOREIGN KEY (record_id, suite, test_id)
            REFERENCES {SCHEMA}.firing_classifications
                (record_id, suite, test_id)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.firing_outside (
        record_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.firing_records(id),
        suite TEXT NOT NULL,
        test_id TEXT NOT NULL,
        firings INT NOT NULL,
        PRIMARY KEY (record_id, suite, test_id)
    )""",
    f"""CREATE OR REPLACE VIEW {SCHEMA}.current_firing_record AS
        SELECT * FROM {SCHEMA}.firing_records
        ORDER BY id DESC LIMIT 1""",
    f"""CREATE OR REPLACE VIEW {SCHEMA}.firing_standings AS
        SELECT c.suite,
               count(*) AS standing,
               count(*) FILTER (WHERE c.class = 'a') AS a,
               count(*) FILTER (WHERE c.class = 'b') AS b,
               count(*) FILTER (WHERE c.class = 'c') AS c,
               count(*) FILTER (WHERE c.class = 'unreached')
                   AS unreached
        FROM {SCHEMA}.firing_classifications c
        WHERE c.record_id = (SELECT id FROM
            {SCHEMA}.current_firing_record)
        GROUP BY c.suite""",
    f"""CREATE OR REPLACE VIEW {SCHEMA}.firing_family_standings AS
        SELECT c.suite, c.family,
               count(*) AS standing,
               count(*) FILTER (WHERE c.class = 'a') AS a,
               count(*) FILTER (WHERE c.class = 'b') AS b,
               count(*) FILTER (WHERE c.class = 'c') AS c,
               count(*) FILTER (WHERE c.class = 'unreached')
                   AS unreached
        FROM {SCHEMA}.firing_classifications c
        WHERE c.record_id = (SELECT id FROM
            {SCHEMA}.current_firing_record)
        GROUP BY c.suite, c.family""",
    # The benchmark results: the spine at run grain.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_results (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        kind TEXT NOT NULL CHECK (kind IN ('setup', 'run',
            'flow-run', 'pack-run', 'pack-drain',
            'prove-setup-run', 'skill-run', 'skill-coverage')),
        run_date DATE,
        arm TEXT,
        configuration TEXT,
        model TEXT,
        gameright_version TEXT,
        agent_id TEXT,
        completion TEXT,
        duration_seconds DOUBLE PRECISION,
        input_tokens BIGINT,
        output_tokens BIGINT,
        cached_tokens BIGINT,
        reasoning_tokens BIGINT,
        total_tokens BIGINT,
        graded_scored INT,
        graded_of INT,
        subject TEXT,
        instrument TEXT,
        provenance TEXT,
        notes TEXT,
        source_file TEXT NOT NULL,
        source_line INT,
        recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    f"""CREATE UNIQUE INDEX IF NOT EXISTS
        benchmark_results_source_line
        ON {SCHEMA}.benchmark_results (source_file, source_line)
        WHERE source_line IS NOT NULL""",
    # setup: the results record's setup cells.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_setup_details (
        run_id BIGINT NOT NULL PRIMARY KEY
            REFERENCES {SCHEMA}.benchmark_results(id),
        tier TEXT,
        prompt_sha256 TEXT,
        turns INT,
        tool_calls INT,
        env_godot TEXT
    )""",
    # run: the results record's run cells, with the environment
    # the cell verified and the attach evidence where it stands.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_run_details (
        run_id BIGINT NOT NULL PRIMARY KEY
            REFERENCES {SCHEMA}.benchmark_results(id),
        battery TEXT,
        run_index INT,
        prompt TEXT,
        success BOOLEAN,
        drift TEXT,
        env_cli TEXT,
        env_mcp TEXT,
        env_godot TEXT,
        env_mcp_mechanism TEXT,
        prompt_sha256 TEXT,
        turns INT,
        tool_calls INT,
        isolation TEXT,
        isolation_reason TEXT,
        evidence_server_command TEXT,
        evidence_server_name TEXT,
        evidence_server_version TEXT,
        evidence_protocol_version TEXT,
        evidence_catalog_count INT,
        evidence_surface_shape TEXT,
        evidence_call_tool TEXT,
        evidence_call_result TEXT,
        evidence_call_result_sha256 TEXT,
        evidence_call_result_bytes INT,
        evidence_mechanism TEXT,
        evidence_call_op TEXT
    )""",
    f"""CREATE TABLE IF NOT EXISTS
        {SCHEMA}.benchmark_run_evidence_arguments (
        run_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.benchmark_results(id),
        key TEXT NOT NULL,
        value_text TEXT NOT NULL,
        value_kind TEXT NOT NULL DEFAULT 'text'
            CHECK (value_kind IN ('text', 'int', 'float',
                'bool')),
        PRIMARY KEY (run_id, key)
    )""",
    f"""CREATE TABLE IF NOT EXISTS
        {SCHEMA}.benchmark_run_evidence_roots (
        run_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.benchmark_results(id),
        root TEXT NOT NULL,
        ordinal INT NOT NULL,
        PRIMARY KEY (run_id, ordinal)
    )""",
    # flow-run: the pipeline descriptor and the scorer's quality.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_flow_details (
        run_id BIGINT NOT NULL PRIMARY KEY
            REFERENCES {SCHEMA}.benchmark_results(id),
        task TEXT,
        arm_hash TEXT,
        g_scenario TEXT,
        usability TEXT,
        unusable_reason TEXT,
        tool_calls INT,
        reads_beyond_packet INT,
        steps INT,
        quality_checks TEXT,
        quality_verdict TEXT
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_flow_stages (
        run_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.benchmark_results(id),
        stage TEXT NOT NULL,
        enabled BOOLEAN,
        impl TEXT,
        language TEXT,
        version INT,
        PRIMARY KEY (run_id, stage)
    )""",
    # pack-run and pack-drain: the pack cells' stated fields,
    # their modifications and interactions as rows.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_pack_details (
        run_id BIGINT NOT NULL PRIMARY KEY
            REFERENCES {SCHEMA}.benchmark_results(id),
        pack TEXT,
        pack_version INT,
        fixture TEXT,
        member TEXT,
        route TEXT,
        downstream TEXT,
        probe TEXT,
        subject_kind TEXT,
        reads INT,
        steering INT,
        stops INT,
        steps INT,
        tool_calls INT
    )""",
    f"""CREATE TABLE IF NOT EXISTS
        {SCHEMA}.benchmark_pack_modifications (
        run_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.benchmark_results(id),
        member TEXT NOT NULL,
        item TEXT NOT NULL,
        ordinal INT NOT NULL,
        PRIMARY KEY (run_id, member, ordinal)
    )""",
    f"""CREATE TABLE IF NOT EXISTS
        {SCHEMA}.benchmark_pack_interactions (
        run_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.benchmark_results(id),
        ordinal INT NOT NULL,
        class TEXT,
        note TEXT,
        planted BOOLEAN,
        PRIMARY KEY (run_id, ordinal)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_pack_bleed (
        run_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.benchmark_results(id),
        item TEXT NOT NULL,
        ordinal INT NOT NULL,
        PRIMARY KEY (run_id, ordinal)
    )""",
    # prove-setup-run: the scorer's correctness and coverage.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_prove_details (
        run_id BIGINT NOT NULL PRIMARY KEY
            REFERENCES {SCHEMA}.benchmark_results(id),
        scenario TEXT,
        task TEXT,
        rep INT,
        godot_version TEXT,
        tool_calls INT,
        steps INT,
        usability TEXT,
        unusable_reason TEXT,
        clean_checks TEXT,
        clean_verdict TEXT,
        mutations_caught INT,
        mutations_planted INT,
        coverage_cases INT,
        coverage_disabled INT,
        coverage_live INT,
        coverage_skipped INT,
        coverage_uncovered_areas INT,
        coverage_unproved_cases INT,
        coverage_unreached_shot_states INT,
        coverage_unrouted_cases INT
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_prove_missed (
        run_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.benchmark_results(id),
        item TEXT NOT NULL,
        ordinal INT NOT NULL,
        PRIMARY KEY (run_id, ordinal)
    )""",
    # skill-run: the skill cells' stated fields.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.benchmark_skill_details (
        run_id BIGINT NOT NULL PRIMARY KEY
            REFERENCES {SCHEMA}.benchmark_results(id),
        operation TEXT,
        skill TEXT,
        skill_version INT,
        skill_tokens INT,
        route TEXT,
        reads INT,
        steps INT,
        tool_calls INT
    )""",
    # skill-coverage: the coverage cells' stated fields.
    f"""CREATE TABLE IF NOT EXISTS
        {SCHEMA}.benchmark_coverage_details (
        run_id BIGINT NOT NULL PRIMARY KEY
            REFERENCES {SCHEMA}.benchmark_results(id),
        operation TEXT,
        skill TEXT,
        state TEXT
    )""",
    f"""CREATE OR REPLACE VIEW {SCHEMA}.benchmark_standings AS
        SELECT kind, arm, count(*) AS rows,
               min(run_date) AS first_date,
               max(run_date) AS last_date
        FROM {SCHEMA}.benchmark_results
        GROUP BY kind, arm""",
    f"""CREATE OR REPLACE VIEW {SCHEMA}.benchmark_latest_by_subject AS
        SELECT subject, kind, count(*) AS rows,
               max(run_date) AS last_date
        FROM {SCHEMA}.benchmark_results
        WHERE subject IS NOT NULL
        GROUP BY subject, kind""",
    # The editable areas (GR #3069): one current account per
    # area, keyed by the code-map row's slug and unique on
    # it, its body the one text carried whole, rewritten in
    # place — the write act stamps the last-write moment,
    # the as-of source.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.editable_areas (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        slug TEXT NOT NULL UNIQUE,
        body TEXT NOT NULL,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    # The notices record (GR #3072): this schema's own
    # record of its notices, and its one recording
    # function — the row and the notice commit together
    # or neither does, in the design record's exact form
    # (GR #3027). The moment is stamped by the write with
    # clock_timestamp(): the firing's moment, not its
    # transaction's start.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.notices (
        id BIGSERIAL PRIMARY KEY,
        channel TEXT NOT NULL,
        payload TEXT NOT NULL,
        fired_at TIMESTAMPTZ NOT NULL
    )""",
    f"""CREATE OR REPLACE FUNCTION {SCHEMA}.record_notice(
        channel TEXT, payload TEXT)
        RETURNS void AS $$
        BEGIN
            INSERT INTO {SCHEMA}.notices
                (channel, payload, fired_at)
            VALUES (channel, payload, clock_timestamp());
            PERFORM pg_notify(channel, payload);
        END;
        $$ LANGUAGE plpgsql""",
    # The state notice (GR #3072; statement 112's end
    # form): one trigger on the editable areas' table,
    # standing on the table and not on any route, firing
    # at the write for every writer through the recording
    # function. The face is an upsert, so INSERT OR
    # UPDATE is the one act — a restated account is
    # exactly the change the notice carries. No DELETE
    # firing stands: no delete face stands on the table.
    # The payload is a key, never the record — the area's
    # slug alone, built by the database's own JSON form
    # so no slug text can break it. The pair stands in
    # the drop-and-create form so the apply act is
    # idempotent whole.
    f"""CREATE OR REPLACE FUNCTION {SCHEMA}.state_area_notify()
        RETURNS trigger AS $$
        BEGIN
            PERFORM {SCHEMA}.record_notice('gameright_state',
                json_build_object('area', NEW.slug)::text);
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql""",
    f"DROP TRIGGER IF EXISTS state_areas_notify ON {SCHEMA}.editable_areas",
    f"""CREATE TRIGGER state_areas_notify
        AFTER INSERT OR UPDATE ON {SCHEMA}.editable_areas
        FOR EACH ROW EXECUTE FUNCTION {SCHEMA}.state_area_notify()""",
    # The working state (GR #3070): a course's own row, and
    # its working list as rows tied to it. Both are current
    # state, restated in place; the closure deletes them.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.working_courses (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        key TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL,
        standing TEXT NOT NULL CHECK (standing IN
            ('standing', 'parked', 'closed')),
        successor_key TEXT,
        opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        closed_at TIMESTAMPTZ
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.working_items (
        id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        course_id BIGINT NOT NULL
            REFERENCES {SCHEMA}.working_courses(id),
        section TEXT NOT NULL,
        ordinal INT NOT NULL,
        body TEXT NOT NULL,
        standing TEXT NOT NULL CHECK (standing IN
            ('open', 'completed', 'struck', 'carried')),
        successor_key TEXT,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        UNIQUE (course_id, section, ordinal)
    )""",
    # The divergence derivation (GR #3071): standings views,
    # read at the asking, over the standing tables — nothing
    # stored, nothing populated. The area grain rests on the
    # two typed facts that stand per area (the current
    # code-map row's standing and version moment, and the
    # statements on the row's own piece) against the area
    # account's last-write stamp; its ground is stated in
    # words on the row, derived with it.
    f"""CREATE OR REPLACE VIEW {SCHEMA}.area_divergences AS
        WITH accounts AS (
            SELECT a.slug, a.updated_at AS account_at,
                   c.system, c.standing AS row_standing,
                   c.created_at AS row_at
            FROM {SCHEMA}.editable_areas a
            JOIN design.current_codemap_rows c
                ON c.slug = a.slug
        )
        SELECT slug, 'design-moved-after-state' AS kind,
               system, row_standing, row_at,
               NULL::BIGINT AS statement_id,
               NULL::TIMESTAMPTZ AS statement_at, account_at,
               'The area''s code-map row was restated after '
               'its account''s last write: the design record '
               'moved, and the account''s currency is in '
               'doubt.' AS ground
        FROM accounts
        WHERE row_standing = 'standing' AND row_at > account_at
        UNION ALL
        SELECT a.slug, 'design-moved-after-state', a.system,
               a.row_standing, a.row_at, s.id, s.created_at,
               a.account_at,
               'A statement stands on the area''s own design '
               'piece, created after its account''s last '
               'write: the design record moved, and the '
               'account''s currency is in doubt.'
        FROM accounts a
        JOIN design.pieces p
            ON p.path = 'design/code-map-rows.d/' || a.slug
                || '.md'
        JOIN design.statements s ON s.piece_id = p.id
        WHERE a.row_standing = 'standing'
            AND s.created_at > a.account_at
        UNION ALL
        SELECT slug, 'state-without-design', system,
               row_standing, row_at, NULL::BIGINT,
               NULL::TIMESTAMPTZ, account_at,
               'The area''s account stands while its '
               'code-map row stands retired: State carries '
               'a present-tense account for an area Design '
               'no longer stands.'
        FROM accounts
        WHERE row_standing = 'retired'""",
    # The step grain (statement 121's comparison, read in
    # place): the design schema's stated routing steps
    # against the layer's worker record. Only jobs whose
    # routing is stated as data stand in it; a worker's
    # stated steps are GR #3026's notation, a canonical-order
    # letter string the layer's own CHECK guards.
    f"""CREATE OR REPLACE VIEW {SCHEMA}.step_divergences AS
        WITH stated AS (
            SELECT w.id AS worker_id, w.name AS worker,
                   w.assignment_routing AS routing,
                   w.assignment_steps AS actual_steps
            FROM public.workers w
            WHERE w.assignment_routing IS NOT NULL
                AND w.assignment_routing <> ''
        )
        SELECT p.worker_id, p.worker, p.routing, rs.ordinal,
               rs.unit, rs.standing AS step_standing,
               p.actual_steps,
               CASE rs.standing
                   WHEN 'required'
                       THEN 'required-step-unrecorded'
                   ELSE 'expected-step-unrecorded'
               END AS kind,
               CASE rs.standing
                   WHEN 'required' THEN
                       'The routing states the step required, '
                       'and the worker record states no such '
                       'step: the job is not complete without '
                       'it, and its standing is defective '
                       '(statement 121).'
                   ELSE
                       'The routing states the step expected, '
                       'and the worker record states no such '
                       'step: a deviation stated, not a defect '
                       '(statement 121).'
               END AS ground
        FROM stated p
        JOIN design.protocol_routing_steps rs
            ON rs.routing = p.routing
        WHERE p.actual_steps IS NULL
            OR position(rs.unit IN p.actual_steps) = 0
        UNION ALL
        SELECT s.worker_id, s.worker, s.routing, NULL::INT,
               u.unit, NULL::TEXT, s.actual_steps,
               'step-unstated-by-routing',
               'The worker record states a step its routing '
               'does not state: stated as data, neither a '
               'defect nor a deviation (statement 121).'
        FROM stated s
        CROSS JOIN LATERAL (
            SELECT DISTINCT substring(s.actual_steps FROM n
                FOR 1) AS unit
            FROM generate_series(1, length(s.actual_steps))
                AS n
        ) u
        WHERE NOT EXISTS (
            SELECT 1 FROM design.protocol_routing_steps rs
            WHERE rs.routing = s.routing AND rs.unit = u.unit
        )""",
)


def apply(conn) -> bool:
    """Stand the State schema on a connection, whole or not at
    all — or read that it already stands, and stand down. The
    specs are idempotent: applying over a standing schema
    changes nothing. Since GR #3165 the apply first reads this
    schema's own form stamp (``formstamp.apply_form``): where
    the stamp names this specs set's digest, the DDL is
    skipped whole — no DDL statement runs, no DDL lock is
    taken — and False stands returned; where the DDL ran,
    True. The caller owns the transaction."""
    return formstamp.apply_form(conn, SCHEMA, SPECS)
