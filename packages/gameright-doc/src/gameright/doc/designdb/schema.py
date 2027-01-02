"""The design database's schema (GR #2750): the design corpus as an
actual database on the shared PostgreSQL server, in a schema of its
own — ``design`` — beside the signal layer's tables, which this
package never alters.

The form follows the signal layer's own schema discipline
(``gameright.signal.domainschema``): the tables are stated whole as
``CREATE TABLE IF NOT EXISTS`` specs, and the apply act runs the
specs and nothing else — a statement that would change a standing
table's shape belongs in an idempotent migration beside this module,
never in a spec edit that silently leaves the standing table behind.

The tables carry the pricing's two strata (GR #2750, comment
8208881526), in the target form the ground-up redesign settled
(design §12.6; the crossing is GR #2972):

- ``pieces`` — one row per corpus piece: its repo path, its stratum.
  The census made row-shaped; the load-graph derives from these rows.
- ``sections`` — the design record's model: one row per section of a
  piece, keyed by its slug, carrying either its body text or its
  document (a genuinely structured value, as JSON), and the
  statement that established it. Sections are append-only: a
  restatement is a newer row, and a piece's current section set is
  the derivation in ``current_sections`` (the latest row per slug),
  so the record keeps its own history without twins. This table
  replaces the stopgap ``facts`` table (one JSON record per fact,
  mutated in place, no establishing statement); the crossing that
  decomposes the standing facts into sections and drops the old
  table is ``sections.cross_facts``, an act of the landing, never
  of ``apply``.
- ``statements`` — the prose stratum's statements and every note the
  write route dispatches: one table, because a note is a statement
  dispatched before its piece's prose carries it — the same thing at
  two moments. The piece reference is a foreign key, so a statement
  naming a piece that does not stand is refused by the schema
  itself: the pricing's consistency-as-constraint, made literal. A
  statement's standing is partly derived: ``statement_standings``
  reads a statement superseded where a successor names it in
  ``supersedes_id``, whatever its stored standing says. A statement
  also carries its adoption naming as data on the row (statement
  112; GR #3060): ``adoption`` — ``boundary``, the default, or
  ``immediate`` — stated at the statement's write, in the checked
  vocabulary the change travel below reads.
- The protocol family (GR #3056; design §2, statements 108/109/122):
  a unit's text stands as sections on its piece, as the corpus's
  prose does; its typed fields stand as typed tables beside the
  corpus tables — ``protocol_units`` (one row per unit: its piece,
  name, tier, mechanical share as text read always with the unit,
  and its DUCTAPE RIG ordinal), ``protocol_artefacts`` (artefacts
  in and out, successor notes among them, a note's addressee a
  unit foreign key), ``protocol_tooling_gaps`` (the mechanical
  share's gaps, named as rows so a cure retires one by its row),
  ``protocol_tools`` (the unit's tool set, in the form the unit
  needs it), ``protocol_variants`` (the variant register: name,
  purpose, standing — the variant's text rides the unit piece's
  sections under ``variant/<name>/…`` slugs), and
  ``protocol_routings`` with ``protocol_routing_steps`` (a
  routing's stated step sequence: each step's unit and its
  standing, expected or required — statement 121). The unit rows
  and the routing rows carry their level and owner as stated
  columns (statement 134): the harness's own records stand at
  level ``harness`` under owner ``GameRight``; a project's
  records stand under its own doc-system instance at level
  ``project``, their owner the project — the two levels are kept
  separate in the data, never merged into one corpus stated as
  harness law. The child tables take their level and owner
  through their unit and routing parents, so no second statement
  of either stands to disagree with the first. A piece's class
  is carried by its path's head (``protocol/…``), never by a
  column: the key already states it, and a second home could
  disagree with it.
- The routes family (GR #3063; design §4, statement 134; the SQL
  Design desk's verdict Beautiful, land it as proposed): the
  routes sections whose content is data stand as typed tables
  beside the fact sections they derive from — ``routes_doors``
  (a door's name as its key, its piece beside it, its file and
  read-when) with ``routes_door_systems`` and
  ``routes_door_jobs`` (the job's uniqueness stated per door);
  the boot declarations — ``routes_boot_paths``,
  ``routes_boot_files``, ``routes_boot_budgets`` with
  ``routes_boot_budget_sets`` and
  ``routes_boot_budget_set_files``, and ``routes_requires`` —
  whose letterhead (``boot.owner`` / ``boot.agents``) stands in
  the authored section, never as rows, and whose tables carry
  no level or owner: the surface column states whose declaration
  each row is; ``routes_worktree_roles`` with
  ``routes_worktree_role_units`` and
  ``routes_worktree_role_files`` (the trunk's files ride with no
  unit rows, as the section states them), and
  ``routes_worktree_routings`` with
  ``routes_worktree_routing_steps`` (the steps as the authored
  names, never letters — the section states names, and a letter
  derivation would be a second statement of the same fact);
  ``routes_file_components`` with
  ``routes_file_component_paths``; ``routes_gates``;
  ``routes_indexes``; and ``routes_triage_weights`` — Triage's
  per-repo weights' stated home, standing at zero rows: no
  weights stand declared anywhere today, and the first declared
  weight is a population, not a migration. The family's
  record-bearing heads (doors, roles, routings, weights) carry
  level and owner as stated columns, as the protocol family's
  heads do; their children take both through their parents.
  Sections outside §4's enumeration stay fact-only in this step,
  named on GR #3063's card so the boundary is the record's.
- The codemap family (GR #3065; design §5, statement 64; the
  SQL Design desk's verdict Beautiful, land it as proposed, all
  four questions as proposed): the code-map's rows as typed
  tables beside the routes family — ``codemap_rows`` (one row
  per authored state of a system's row, keyed by the slug, the
  system cell authored whole — name and gloss together, because
  the gloss carries placement decisions in prose and splitting
  it would author a second text) with ``codemap_row_paths``
  beneath it (the tick as authored, its resolved path by the
  standing parse, the separator that follows it in the cell as
  authored, and its ordinal — the separator stands as part of
  the tick's authored carriage because the standing cells join
  their ticks two ways, comma and semicolon, and the render
  reproduces the live cell byte-for-byte only with it). The
  family is append-only under the schema's authored-record
  discipline, as statements and sections are — this table IS
  the authored record, nothing stands behind it to re-derive
  from, so a restatement supersedes and a system's retirement
  is a superseding row carrying the terminal standing
  (``retired``, in the vocabulary below), never a delete. The
  current standings compose the map, read through
  ``current_codemap_rows`` (the latest row per slug). Door and
  jobs are NOT columns here: statement 64 makes door/job and
  the code-map row one identity, and a row's door is the routes
  family's own statement of that fact (``routes_door_systems``,
  the doorless declaration beside it), derived at read — an
  authored door column would be a second statement of it, free
  to disagree. The rows' head — the prose standing above the
  table in ``design/code-map-rows.md`` — remains a design
  piece; its text stands as a section on that piece, and the
  file becomes the render of the piece plus the composed
  table. A row write fires the design notice through the
  family's own trigger below: the payload is the head piece's
  key, as every firing's payload is a key, never the record.

The change travel (GR #3011; design statements 69, 70 and 112, the
SQL Design desk's verdicts Beautiful — GR #3060 for the protocol
channel's form): a row-level trigger on each write face —
``statements`` and ``sections`` — fires the notice at the write,
for every writer, the trigger standing on the tables and not on
any route. The travel splits by the written piece's class, read
from its path's head (``protocol/…``) at the firing — the key
stating the class, never a column — and, within the protocol
class, by face: a protocol statement fires ``gameright_design``
(the fold wake: machinery travel, as a design statement does),
and a protocol section fires ``gameright_protocol``, the change's
own channel, at the moment the change lands — a statement changes
no standing text until its fold lands, so the protocol channel
fires at the section write, never at the statement. A design
piece's writes travel the design route whole, as they always
have. The payload is a key, never the record: the piece id, with
the statement id where the written row names a single statement,
and — on the protocol channel — the unit's letter where the piece
is a unit's piece, resolved through ``protocol_units`` at the
firing; a protocol piece carrying no unit fires with the piece
key alone, the letter absent, never fabricated. A write that
lands a statement and its section in one transaction states the
same key on both faces, and the database delivers the pair once —
the overlap's discipline is the payload's. A desk's wake route
subscribes and re-reads the design for its areas; the notice on
the write is the completion notice, the fold standing performed
at write time by the routes themselves, so no second channel
stands for a consolidation that has no separate act.

Where a protocol statement stands marked ``immediate``, its
landing fires the interrupt at the landing, before any fold: on
``gameright_protocol``, keyed by unit, the payload carrying the
adoption marker as a stated key field; and on ``gameright_design``
in its stop form — the design firing for that statement carries
the marker as a stated key field, the one firing being both the
fold wake and the stop running work reads. On a design piece the
marker is inert beyond naming: the design channel's firing at a
settlement's landing already is the interrupt. No kind names the
adoption (kinds name a statement's species; adoption timing is
orthogonal to species) and no marker in the body carries it (a
firing route parsing bodies is prose computation on the firing
path, refused by statement 103); the why needs no field — the
statement's body is the why.

The notices record (GR #3027, the same desk's verdict: capture at
the firing, in the firing's transaction, through one recording
function per schema): this schema keeps its own record — the
``notices`` table below — and its own recording function,
``record_notice``, which writes the notice's row and fires
``pg_notify`` in the firing's own transaction, so the row and the
notice commit together or neither does. The design schema's
record stands under its own jurisdiction: the layer's table never
carries a design notice, and a design write never depends on the
layer's table standing. The page's read composes the two records
into one stream. Retention is seven days, pruned by the
deployment's standing course, as the layer's record is.

The form stamp (GR #3165, the same desk's verdict on GR #3161's
gate item): the apply stands down when the schema's standing form
already stands. ``schema_form`` — the schema's own meta home, one
row — records the digest of the last completed apply's stated
specs, written in that apply's own transaction; an act whose
specs digest to the stamp's word skips the DDL whole on plain
reads and takes no DDL lock, so in the steady state no design act
convoys behind another's apply and no apply stands in a lock
cycle with the Document worker's re-read. The transition window
(the first act after a specs change runs the full apply) is the
bounded retry's ground, and the apply act itself runs under a
bounded lock wait the ``formstamp`` module states with its
ground. The advisory-lock discipline stands refused on the
verdict's two grounds and is not built here.
"""
from __future__ import annotations

from . import formstamp

#: The schema this package owns. Every statement below is qualified
#: with it; no statement here names another schema's table.
SCHEMA = "design"

SPECS: tuple[str, ...] = (
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}",
    # The form stamp's home (GR #3165): one row, keyed by
    # the constant, carrying the digest of the last
    # completed apply's stated form and the moment it
    # landed. The apply reads it before anything else and
    # writes it last, in its own transaction — see
    # ``formstamp``.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.schema_form (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        digest TEXT NOT NULL,
        applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.pieces (
        id BIGSERIAL PRIMARY KEY,
        path TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL DEFAULT '',
        stratum TEXT NOT NULL CHECK (stratum IN ('fact', 'prose')),
        standing TEXT NOT NULL DEFAULT 'standing',
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.statements (
        id BIGSERIAL PRIMARY KEY,
        piece_id BIGINT NOT NULL REFERENCES {SCHEMA}.pieces(id),
        kind TEXT NOT NULL CHECK (kind IN
            ('settlement', 'question', 'declaration', 'finding', 'note')),
        body TEXT NOT NULL,
        standing TEXT NOT NULL DEFAULT 'standing' CHECK (standing IN
            ('standing', 'open', 'superseded')),
        source TEXT NOT NULL DEFAULT '',
        author TEXT NOT NULL DEFAULT '',
        supersedes_id BIGINT REFERENCES {SCHEMA}.statements(id),
        adoption TEXT NOT NULL DEFAULT 'boundary' CHECK (adoption IN
            ('boundary', 'immediate')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    # A section's document stands as JSON, not JSONB, deliberately:
    # a document's key order is part of its form, and JSONB silently
    # re-orders a document's nested keys — the render would hand a
    # piece back with its insides shuffled. The json type keeps the
    # document's text as written; the routes write it in the
    # canonical serialization, so the standing text is still one
    # form, never two. A scalar value stands in the body as its JSON
    # text, so a string and a number never collide in one column's
    # reading. Exactly one of body / document stands on a row: the
    # CHECK is the model's shape stated where it cannot drift.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.sections (
        id BIGSERIAL PRIMARY KEY,
        piece_id BIGINT NOT NULL REFERENCES {SCHEMA}.pieces(id),
        slug TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0,
        body TEXT,
        document JSON,
        statement_id BIGINT REFERENCES {SCHEMA}.statements(id),
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        CHECK ((body IS NULL) <> (document IS NULL))
    )""",
    f"""CREATE INDEX IF NOT EXISTS sections_current_idx
        ON {SCHEMA}.sections (piece_id, slug, id DESC)""",
    # The current section set: the latest row per (piece, slug).
    # The render and the snapshot read this derivation, never the
    # raw table, so history and currency are one read apart and
    # never two tables.
    f"""CREATE OR REPLACE VIEW {SCHEMA}.current_sections AS
        SELECT DISTINCT ON (piece_id, slug)
            id, piece_id, slug, ordinal, body, document, statement_id,
            created_at
        FROM {SCHEMA}.sections
        ORDER BY piece_id, slug, id DESC""",
    # A statement's standing, completed by its chain: superseded
    # where a successor names the row, else the stored standing.
    f"""CREATE OR REPLACE VIEW {SCHEMA}.statement_standings AS
        SELECT s.id,
            CASE WHEN EXISTS (
                SELECT 1 FROM {SCHEMA}.statements n
                WHERE n.supersedes_id = s.id
            ) THEN 'superseded' ELSE s.standing END AS standing
        FROM {SCHEMA}.statements s""",
    # The protocol family (GR #3056): the units' typed fields as
    # typed tables. The letter set, the tiers, the standings, and
    # the step standings are checked against the vocabularies this
    # module states once (UNIT_LETTERS and its siblings below), so
    # the population's data and the schema's constraints are one
    # statement of each set.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.protocol_units (
        letter TEXT PRIMARY KEY CHECK (letter IN
            ('D', 'U', 'C', 'T', 'A', 'P', 'E', 'R', 'I', 'G')),
        piece_id BIGINT NOT NULL UNIQUE REFERENCES {SCHEMA}.pieces(id),
        name TEXT NOT NULL,
        tier TEXT NOT NULL CHECK (tier IN
            ('machinery', 'local-model', 'frontier')),
        mechanical_share TEXT NOT NULL DEFAULT '',
        level TEXT NOT NULL DEFAULT 'harness' CHECK (level IN
            ('harness', 'project')),
        owner TEXT NOT NULL DEFAULT 'GameRight',
        ordinal INTEGER NOT NULL
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.protocol_artefacts (
        id BIGSERIAL PRIMARY KEY,
        unit TEXT NOT NULL REFERENCES {SCHEMA}.protocol_units(letter),
        direction TEXT NOT NULL CHECK (direction IN ('in', 'out')),
        name TEXT NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ('artefact', 'successor-note')),
        addressed_to TEXT REFERENCES {SCHEMA}.protocol_units(letter),
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.protocol_tooling_gaps (
        id BIGSERIAL PRIMARY KEY,
        unit TEXT NOT NULL REFERENCES {SCHEMA}.protocol_units(letter),
        gap TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.protocol_tools (
        id BIGSERIAL PRIMARY KEY,
        unit TEXT NOT NULL REFERENCES {SCHEMA}.protocol_units(letter),
        tool TEXT NOT NULL,
        form TEXT NOT NULL DEFAULT '',
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.protocol_variants (
        id BIGSERIAL PRIMARY KEY,
        unit TEXT NOT NULL REFERENCES {SCHEMA}.protocol_units(letter),
        name TEXT NOT NULL,
        purpose TEXT NOT NULL DEFAULT '',
        standing TEXT NOT NULL DEFAULT 'standing' CHECK (standing IN
            ('standing', 'open', 'superseded')),
        UNIQUE (unit, name)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.protocol_routings (
        name TEXT PRIMARY KEY,
        label TEXT NOT NULL DEFAULT '',
        level TEXT NOT NULL DEFAULT 'harness' CHECK (level IN
            ('harness', 'project')),
        owner TEXT NOT NULL DEFAULT 'GameRight'
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.protocol_routing_steps (
        id BIGSERIAL PRIMARY KEY,
        routing TEXT NOT NULL REFERENCES {SCHEMA}.protocol_routings(name),
        ordinal INTEGER NOT NULL,
        unit TEXT NOT NULL REFERENCES {SCHEMA}.protocol_units(letter),
        standing TEXT NOT NULL CHECK (standing IN ('expected', 'required')),
        UNIQUE (routing, ordinal)
    )""",
    # The routes family (GR #3063): the routes sections whose
    # content is data, as typed tables. Each table's key stands
    # stated here, in the family's discipline: the heads keyed
    # by their names, the boot children by the (surface, file)
    # and (set, file) pairs their sections state, the remaining
    # children by row with their ordinal. The record-bearing
    # heads carry the level vocabulary this module states once
    # (LEVELS below), checked in the same words the protocol
    # family's heads state.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_doors (
        door TEXT PRIMARY KEY,
        piece_id BIGINT NOT NULL UNIQUE REFERENCES {SCHEMA}.pieces(id),
        file TEXT NOT NULL DEFAULT '',
        read_when TEXT NOT NULL DEFAULT '',
        level TEXT NOT NULL DEFAULT 'harness' CHECK (level IN
            ('harness', 'project')),
        owner TEXT NOT NULL DEFAULT 'GameRight'
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_door_systems (
        id BIGSERIAL PRIMARY KEY,
        door TEXT NOT NULL REFERENCES {SCHEMA}.routes_doors(door),
        system TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_door_jobs (
        id BIGSERIAL PRIMARY KEY,
        door TEXT NOT NULL REFERENCES {SCHEMA}.routes_doors(door),
        job TEXT NOT NULL,
        path TEXT NOT NULL DEFAULT '',
        ordinal INTEGER NOT NULL DEFAULT 0,
        UNIQUE (door, job)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_boot_paths (
        surface TEXT PRIMARY KEY,
        path TEXT NOT NULL
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_boot_files (
        surface TEXT NOT NULL,
        file TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (surface, file)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_boot_budgets (
        file TEXT PRIMARY KEY,
        bytes INTEGER NOT NULL
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_boot_budget_sets (
        name TEXT PRIMARY KEY,
        bytes INTEGER NOT NULL
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_boot_budget_set_files (
        set_name TEXT NOT NULL REFERENCES
            {SCHEMA}.routes_boot_budget_sets(name),
        file TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (set_name, file)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_requires (
        surface TEXT NOT NULL,
        file TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (surface, file)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_worktree_roles (
        role TEXT PRIMARY KEY,
        level TEXT NOT NULL DEFAULT 'harness' CHECK (level IN
            ('harness', 'project')),
        owner TEXT NOT NULL DEFAULT 'GameRight'
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_worktree_role_units (
        id BIGSERIAL PRIMARY KEY,
        role TEXT NOT NULL REFERENCES {SCHEMA}.routes_worktree_roles(role),
        unit TEXT NOT NULL REFERENCES {SCHEMA}.protocol_units(letter),
        ordinal INTEGER NOT NULL DEFAULT 0,
        UNIQUE (role, unit)
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_worktree_role_files (
        id BIGSERIAL PRIMARY KEY,
        role TEXT NOT NULL REFERENCES {SCHEMA}.routes_worktree_roles(role),
        file TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_worktree_routings (
        name TEXT PRIMARY KEY,
        level TEXT NOT NULL DEFAULT 'harness' CHECK (level IN
            ('harness', 'project')),
        owner TEXT NOT NULL DEFAULT 'GameRight'
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_worktree_routing_steps (
        id BIGSERIAL PRIMARY KEY,
        routing TEXT NOT NULL REFERENCES
            {SCHEMA}.routes_worktree_routings(name),
        role TEXT NOT NULL REFERENCES {SCHEMA}.routes_worktree_roles(role),
        step TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_file_components (
        component TEXT PRIMARY KEY
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_file_component_paths (
        id BIGSERIAL PRIMARY KEY,
        component TEXT NOT NULL REFERENCES
            {SCHEMA}.routes_file_components(component),
        path TEXT NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_gates (
        gate TEXT PRIMARY KEY,
        file TEXT NOT NULL DEFAULT '',
        when_text TEXT NOT NULL DEFAULT ''
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_indexes (
        topic TEXT PRIMARY KEY,
        path TEXT NOT NULL DEFAULT ''
    )""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.routes_triage_weights (
        repo TEXT PRIMARY KEY,
        weight NUMERIC NOT NULL,
        level TEXT NOT NULL DEFAULT 'harness' CHECK (level IN
            ('harness', 'project')),
        owner TEXT NOT NULL DEFAULT 'GameRight'
    )""",
    # The codemap family (GR #3065): the code-map's rows as an
    # append-only authored record. A row's states accumulate
    # under its slug; the current row per slug is the
    # derivation in current_codemap_rows, and the map composes
    # from the rows standing `standing` there. The paths are
    # children of one row state: the tick as authored, its
    # resolved path, the separator following it in the cell,
    # and its ordinal.
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.codemap_rows (
        id BIGSERIAL PRIMARY KEY,
        slug TEXT NOT NULL,
        system TEXT NOT NULL,
        standing TEXT NOT NULL DEFAULT 'standing' CHECK (standing IN
            ('standing', 'superseded', 'retired')),
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
    f"""CREATE INDEX IF NOT EXISTS codemap_rows_slug_idx
        ON {SCHEMA}.codemap_rows (slug, id DESC)""",
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.codemap_row_paths (
        id BIGSERIAL PRIMARY KEY,
        row_id BIGINT NOT NULL REFERENCES {SCHEMA}.codemap_rows(id),
        tick TEXT NOT NULL,
        resolved TEXT NOT NULL DEFAULT '',
        separator TEXT NOT NULL DEFAULT '',
        ordinal INTEGER NOT NULL DEFAULT 0
    )""",
    # The current row set: the latest row per slug, as the
    # sections' current set is the latest row per (piece, slug).
    f"""CREATE OR REPLACE VIEW {SCHEMA}.current_codemap_rows AS
        SELECT DISTINCT ON (slug)
            id, slug, system, standing, created_at
        FROM {SCHEMA}.codemap_rows
        ORDER BY slug, id DESC""",
    # The notices record (GR #3027): this schema's own
    # record of its notices, and its one recording
    # function — the row and the notice commit together
    # or neither does. The moment is stamped by the
    # write with clock_timestamp(): the firing's moment,
    # not its transaction's start.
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
    # The change travel (GR #3011; GR #3060): one function per
    # write face, in the layer's notify form — a statements row
    # names its own id; a sections row names its establishing
    # statement where it carries one. The payload is a key,
    # never the record. Each function reads the written piece's
    # class from its path's head at the firing: within the
    # protocol class the pair splits by face (statements to the
    # design wake, sections to the protocol channel), and a
    # protocol statement marked immediate fires its interrupt
    # on both channels at its landing. The trigger pairs stand
    # in the drop-and-create form so the apply act is idempotent
    # whole. Their firing routes through the recording function
    # (GR #3027): the notice lands in this schema's record in
    # the firing's own transaction.
    f"""CREATE OR REPLACE FUNCTION {SCHEMA}.design_statement_notify()
        RETURNS trigger AS $$
        DECLARE
            piece_path TEXT;
            unit_letter TEXT;
        BEGIN
            SELECT path INTO piece_path
                FROM {SCHEMA}.pieces WHERE id = NEW.piece_id;
            IF split_part(piece_path, '/', 1) = 'protocol'
                AND NEW.adoption = 'immediate' THEN
                SELECT letter INTO unit_letter
                    FROM {SCHEMA}.protocol_units
                    WHERE piece_id = NEW.piece_id;
                PERFORM {SCHEMA}.record_notice('gameright_design',
                    '{{"piece":' || NEW.piece_id::text
                    || ',"statement":' || NEW.id::text
                    || ',"adoption":"immediate"}}');
                PERFORM {SCHEMA}.record_notice('gameright_protocol',
                    '{{"piece":' || NEW.piece_id::text
                    || ',"statement":' || NEW.id::text
                    || CASE WHEN unit_letter IS NOT NULL
                        THEN ',"unit":"' || unit_letter || '"'
                        ELSE '' END
                    || ',"adoption":"immediate"}}');
            ELSE
                PERFORM {SCHEMA}.record_notice('gameright_design',
                    '{{"piece":' || NEW.piece_id::text
                    || ',"statement":' || NEW.id::text || '}}');
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql""",
    f"DROP TRIGGER IF EXISTS design_statements_notify ON {SCHEMA}.statements",
    f"""CREATE TRIGGER design_statements_notify
        AFTER INSERT ON {SCHEMA}.statements
        FOR EACH ROW EXECUTE FUNCTION {SCHEMA}.design_statement_notify()""",
    f"""CREATE OR REPLACE FUNCTION {SCHEMA}.design_section_notify()
        RETURNS trigger AS $$
        DECLARE
            piece_path TEXT;
            unit_letter TEXT;
        BEGIN
            SELECT path INTO piece_path
                FROM {SCHEMA}.pieces WHERE id = NEW.piece_id;
            IF split_part(piece_path, '/', 1) = 'protocol' THEN
                SELECT letter INTO unit_letter
                    FROM {SCHEMA}.protocol_units
                    WHERE piece_id = NEW.piece_id;
                PERFORM {SCHEMA}.record_notice('gameright_protocol',
                    '{{"piece":' || NEW.piece_id::text
                    || CASE WHEN NEW.statement_id IS NOT NULL
                        THEN ',"statement":' || NEW.statement_id::text
                        ELSE '' END
                    || CASE WHEN unit_letter IS NOT NULL
                        THEN ',"unit":"' || unit_letter || '"'
                        ELSE '' END
                    || '}}');
            ELSE
                PERFORM {SCHEMA}.record_notice('gameright_design',
                    '{{"piece":' || NEW.piece_id::text
                    || CASE WHEN NEW.statement_id IS NOT NULL
                        THEN ',"statement":' || NEW.statement_id::text
                        ELSE '' END
                    || '}}');
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql""",
    f"DROP TRIGGER IF EXISTS design_sections_notify ON {SCHEMA}.sections",
    f"""CREATE TRIGGER design_sections_notify
        AFTER INSERT ON {SCHEMA}.sections
        FOR EACH ROW EXECUTE FUNCTION {SCHEMA}.design_section_notify()""",
    # The codemap family's travel (GR #3065): a row write is a
    # design write, and its notice fires on the design channel
    # through this schema's recording function, in the firing's
    # own transaction — the payload the head piece's key, the
    # rows' one piece home. A write standing before the head
    # piece stands fires nothing: the family's write routes
    # refuse without the piece, so the silence names no write
    # the routes carried.
    f"""CREATE OR REPLACE FUNCTION {SCHEMA}.design_codemap_notify()
        RETURNS trigger AS $$
        DECLARE
            head_id BIGINT;
        BEGIN
            SELECT id INTO head_id FROM {SCHEMA}.pieces
                WHERE path = 'design/code-map-rows.md';
            IF head_id IS NOT NULL THEN
                PERFORM {SCHEMA}.record_notice('gameright_design',
                    '{{"piece":' || head_id::text || '}}');
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql""",
    f"DROP TRIGGER IF EXISTS design_codemap_notify ON {SCHEMA}.codemap_rows",
    f"""CREATE TRIGGER design_codemap_notify
        AFTER INSERT ON {SCHEMA}.codemap_rows
        FOR EACH ROW EXECUTE FUNCTION {SCHEMA}.design_codemap_notify()""",
)

#: The standing-shape migrations, in the module's discipline
#: (above): idempotent statements carrying a standing table to
#: the shape the specs state for a fresh one, run by the apply
#: act after the specs. A table already carrying the shape is
#: untouched; a standing row takes the stated default.
MIGRATIONS: tuple[str, ...] = (
    # GR #3060 (statement 112): the adoption column on a
    # standing statements table — the same definition the spec
    # states for a fresh table; a standing row takes the
    # default, boundary.
    f"""ALTER TABLE {SCHEMA}.statements
        ADD COLUMN IF NOT EXISTS adoption TEXT NOT NULL
            DEFAULT 'boundary'
            CHECK (adoption IN ('boundary', 'immediate'))""",
)

#: The statement kinds the write route accepts — the schema's CHECK
#: stated once here so the command's choices and the table's
#: constraint cannot drift apart.
STATEMENT_KINDS: tuple[str, ...] = (
    "settlement",
    "question",
    "declaration",
    "finding",
    "note",
)

#: The adoption vocabulary (statement 112; GR #3060): a
#: statement's change takes effect at the next assembly
#: boundary, or — where continued use of what it changes is
#: itself the harm — immediately, its landing firing the
#: interrupt. The statements table's CHECK states the same
#: set; the write route refuses a naming outside it in plain
#: words before the schema's backstop speaks.
ADOPTIONS: tuple[str, ...] = ("boundary", "immediate")

#: The protocol family's letters, in the notation's canonical
#: order (DUCTAPE RIG, design §2.1): the unit table's CHECK and
#: the population's order both read this one statement of the set.
UNIT_LETTERS: tuple[str, ...] = (
    "D", "U", "C", "T", "A", "P", "E", "R", "I", "G",
)

#: A unit's tier: the lightest worker class that performs it
#: (design §2.2) — the unit table's CHECK, stated once here.
UNIT_TIERS: tuple[str, ...] = ("machinery", "local-model", "frontier")

#: The corpus's standing vocabulary, which the variants register's
#: standing column checks against (the SQL Design desk's precision
#: on GR #3056: an unchecked standing is a value nobody can
#: predicate on). The statements table's CHECK states the same set.
STANDINGS: tuple[str, ...] = ("standing", "open", "superseded")

#: A codemap row's standings (GR #3065): the row stands, is
#: superseded by a newer row under its slug, or stands retired
#: — the terminal standing a system's retirement is recorded
#: by, a superseding row carrying it, never a delete. The
#: codemap_rows table's CHECK states the same set.
CODEMAP_STANDINGS: tuple[str, ...] = ("standing", "superseded", "retired")

#: A routing step's standing (statement 121): expected for the
#: stated sequence, required for the steps a job is defective
#: without.
STEP_STANDINGS: tuple[str, ...] = ("expected", "required")

#: A protocol record's level (statement 134): the harness's own
#: record, or a project's record under its own instance — the
#: unit and routing tables' CHECK, stated once here. A record's
#: owner is the project whose record it is (the harness's own
#: records are GameRight's); the owner set is the projects
#: themselves, so no vocabulary checks it.
LEVELS: tuple[str, ...] = ("harness", "project")


def apply(conn) -> bool:
    """Stand the schema on a connection, whole or not at all —
    or read that it already stands, and stand down.

    The specs are idempotent: applying over a standing schema
    changes nothing. The migrations follow the specs, carrying
    a standing table to the specs' stated shape in the same
    idempotent form. Since GR #3165 the apply first reads the
    form stamp (``formstamp.apply_form``): where the stamp
    names this specs set's digest, the DDL is skipped whole —
    no DDL statement runs, no DDL lock is taken — and False
    stands returned; where the DDL ran, True. The caller owns
    the transaction.
    """
    return formstamp.apply_form(conn, SCHEMA, SPECS, MIGRATIONS)
