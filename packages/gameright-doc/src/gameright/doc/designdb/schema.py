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

Three tables carry the pricing's two strata (GR #2750, comment
8208881526):

- ``pieces`` — one row per corpus piece: its repo path, its stratum.
  The census made row-shaped; the load-graph derives from these rows.
- ``facts`` — the fact-shaped stratum's records, one row per record,
  the record itself as JSONB. A fact file's rows author the file; the
  file renders from them (``render``).
- ``statements`` — the prose stratum's statements and every note the
  write route dispatches: one table, because a note is a statement
  dispatched before its piece's prose carries it — the same thing at
  two moments. The piece reference is a foreign key, so a statement
  naming a piece that does not stand is refused by the schema
  itself: the pricing's consistency-as-constraint, made literal.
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
    f"""CREATE TABLE IF NOT EXISTS {SCHEMA}.facts (
        id BIGSERIAL PRIMARY KEY,
        piece_id BIGINT NOT NULL REFERENCES {SCHEMA}.pieces(id),
        fact_key TEXT NOT NULL,
        record JSONB NOT NULL,
        ordinal INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        UNIQUE (piece_id, fact_key)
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
