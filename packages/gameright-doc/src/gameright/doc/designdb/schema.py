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
  ``supersedes_id``, whatever its stored standing says.
"""
from __future__ import annotations

#: The schema this package owns. Every statement below is qualified
#: with it; no statement here names another schema's table.
SCHEMA = "design"

SPECS: tuple[str, ...] = (
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}",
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


def apply(conn) -> None:
    """Stand the schema on a connection, whole or not at all.

    The specs are idempotent: applying over a standing schema
    changes nothing. The caller owns the transaction.
    """
    with conn.cursor() as cur:
        for spec in SPECS:
            cur.execute(spec)
