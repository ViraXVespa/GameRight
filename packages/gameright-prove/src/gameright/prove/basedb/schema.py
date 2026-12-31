"""The baselines schemas: one per repo (baselines_gameright,
baselines_depthdriver) on the house's shared PostgreSQL, per the
rebuild plan's per-repo-schema form, ruled Beautiful by the SQL
Design desk on GR #2976.

Tables:
- records — one row per baseline record, content-addressed:
  (digest, context) is the identity. A record's digest is the
  sha256 of its canonical JSON (baselinerecords.record_digest);
  the same decision banked in two contexts is two rows of one
  digest, and the landed context's rows are the standing chain.
  entry stands as JSON (never JSONB): the fold's payload
  serializes from it, and the writers' byte form is the standing
  key order's to keep. record_json carries the record's whole
  canonical form beside the columns, so a row rebuilds its
  record exactly — a historical record's digest covers its
  self-declared baseline field, which two writer generations
  wrote in two forms, and the columns alone cannot restate it.
- record_links — the after-chain as rows: (digest, position,
  after_digest). A claim has no links; chain_claims writes the
  chained record (a new digest) in the landed context.
- layer_relations (DepthDriver's schema only) — the layer
  baseline's own model, on the Author's ruling (GR #2976): its
  (from, to) pairs are a fourth key shape the records grammar
  does not carry, so the relations stand as their own typed
  table rather than a forced fit; the baseline's file stands
  in the tree as the table's render.
- growth_records — DepthDriver's growth ledger typed: the .d
  files' flat records as columns, their fold the rows in
  (source_file, position) order. The entry's own JSON stands
  beside the columns: two writer generations wrote the ledger's
  entries in two key orders, and the fold's byte form is the
  entries' own — the columns serve queries, the entry carries
  the render, as records.entry does for the baselines.

Views:
- fold_heads — per (baseline, key_kind, key_name): the chain's
  head (the sink — a chain record no record of the same entry
  succeeds), its entry, and the problem flags (fork, cycle,
  stray) carried as data, never silently resolved.
- fold_entries — the payload entry per entry-key after the
  claims application: the greatest standing claim by the fold's
  judged weight (digest breaking ties) governs; a discharge
  claim removes the entry; a discharge standing against a
  standing-form claim flags the genuine conflict.
- growth_fold — the growth ledger's fold, in standing order.
"""

from __future__ import annotations

SCHEMAS = {
    "gameright": "baselines_gameright",
    "depthdriver": "baselines_depthdriver",
}

_RECORD_KINDS = ("bank", "raise", "shrink", "restate", "remove", "resolve")
_KEY_KINDS = ("path", "dupe", "component")

_TABLES = """
CREATE TABLE IF NOT EXISTS {s}.records (
    digest TEXT NOT NULL,
    context TEXT NOT NULL DEFAULT 'landed',
    baseline TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ({kinds})),
    key_kind TEXT NOT NULL CHECK (key_kind IN ({key_kinds})),
    key_name TEXT NOT NULL,
    entry JSON,
    record_json JSON,
    is_claim BOOLEAN NOT NULL,
    source_file TEXT NOT NULL DEFAULT '',
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (digest, context)
);
CREATE TABLE IF NOT EXISTS {s}.record_links (
    digest TEXT NOT NULL,
    position INT NOT NULL,
    after_digest TEXT NOT NULL,
    PRIMARY KEY (digest, position)
);
CREATE INDEX IF NOT EXISTS records_entry_idx
    ON {s}.records (baseline, key_kind, key_name) WHERE NOT is_claim;
CREATE INDEX IF NOT EXISTS records_claims_idx
    ON {s}.records (baseline, key_kind, key_name) WHERE is_claim;
CREATE TABLE IF NOT EXISTS {s}.growth_records (
    source_file TEXT NOT NULL,
    position INT NOT NULL,
    baseline TEXT NOT NULL,
    path TEXT NOT NULL,
    from_bytes INT,
    to_bytes INT,
    reason TEXT,
    issue TEXT,
    entry JSON NOT NULL,
    PRIMARY KEY (source_file, position)
);
"""

_VIEWS = """
CREATE OR REPLACE VIEW {s}.fold_heads AS
WITH RECURSIVE chain AS (
    SELECT * FROM {s}.records WHERE NOT is_claim AND context = 'landed'
),
chain_count AS (
    SELECT baseline, key_kind, key_name, count(*) AS n
    FROM chain GROUP BY 1, 2, 3
),
sinks AS (
    SELECT c.* FROM chain c
    WHERE NOT EXISTS (
        SELECT 1 FROM chain o
        JOIN {s}.record_links l ON l.digest = o.digest
        WHERE o.baseline = c.baseline AND o.key_kind = c.key_kind
          AND o.key_name = c.key_name AND l.after_digest = c.digest
    )
),
sink_count AS (
    SELECT baseline, key_kind, key_name, count(*) AS n, min(digest) AS head
    FROM sinks GROUP BY 1, 2, 3
),
reach AS (
    SELECT sc.baseline, sc.key_kind, sc.key_name, sc.head AS digest
    FROM sink_count sc WHERE sc.n = 1
    UNION
    SELECT r.baseline, r.key_kind, r.key_name, l.after_digest
    FROM reach r
    JOIN {s}.record_links l ON l.digest = r.digest
    JOIN chain c ON c.digest = l.after_digest
        AND c.baseline = r.baseline AND c.key_kind = r.key_kind
        AND c.key_name = r.key_name
),
reach_count AS (
    SELECT baseline, key_kind, key_name, count(*) AS n
    FROM reach GROUP BY 1, 2, 3
)
SELECT cc.baseline, cc.key_kind, cc.key_name,
       CASE WHEN sc.n = 1 THEN sc.head END AS head_digest,
       h.entry AS head_entry,
       COALESCE(sc.n, 0) AS sink_count,
       COALESCE(rc.n, 0) AS reachable,
       cc.n AS chain_records,
       CASE
           WHEN COALESCE(sc.n, 0) = 0 THEN 'cycle'
           WHEN sc.n > 1 THEN 'fork'
           WHEN COALESCE(rc.n, 0) < cc.n THEN 'stray'
           ELSE ''
       END AS problem
FROM chain_count cc
LEFT JOIN sink_count sc
  ON sc.baseline = cc.baseline AND sc.key_kind = cc.key_kind
 AND sc.key_name = cc.key_name
LEFT JOIN reach_count rc
  ON rc.baseline = cc.baseline AND rc.key_kind = cc.key_kind
 AND rc.key_name = cc.key_name
LEFT JOIN {s}.records h ON h.digest = sc.head AND sc.n = 1;

CREATE OR REPLACE VIEW {s}.fold_entries AS
WITH entries AS (
    SELECT baseline, key_kind, key_name FROM {s}.fold_heads
    UNION
    SELECT baseline, key_kind, key_name FROM {s}.records
    WHERE is_claim AND context IN ('landed')
),
claims AS (
    SELECT r.baseline, r.key_kind, r.key_name,
           count(*) FILTER (WHERE r.entry IS NOT NULL) AS standing,
           count(*) FILTER (WHERE r.entry IS NULL) AS discharge
    FROM {s}.records r
    WHERE r.is_claim AND r.context = 'landed'
    GROUP BY 1, 2, 3
),
winner AS (
    SELECT DISTINCT ON (r.baseline, r.key_kind, r.key_name)
           r.baseline, r.key_kind, r.key_name, r.entry
    FROM {s}.records r
    WHERE r.is_claim AND r.context = 'landed' AND r.entry IS NOT NULL
    ORDER BY r.baseline, r.key_kind, r.key_name,
             (CASE
                 WHEN r.key_kind = 'dupe' THEN
                     CASE WHEN jsonb_typeof((r.entry::jsonb) -> 'paths') = 'array'
                          THEN jsonb_array_length((r.entry::jsonb) -> 'paths')
                          ELSE -1 END
                 WHEN ((r.entry::jsonb) ->> 'bytes') ~ '^-?[0-9]+$'
                     THEN ((r.entry::jsonb) ->> 'bytes')::int
                 ELSE -1
              END) DESC,
             r.digest DESC
)
SELECT e.baseline, e.key_kind, e.key_name,
       CASE
           WHEN COALESCE(c.standing, 0) > 0 AND COALESCE(c.discharge, 0) > 0
               THEN fh.head_entry
           WHEN COALESCE(c.discharge, 0) > 0 THEN NULL
           WHEN w.entry IS NOT NULL THEN w.entry
           ELSE fh.head_entry
       END AS entry,
       CASE
           WHEN fh.problem <> '' THEN fh.problem
           WHEN COALESCE(c.standing, 0) > 0 AND COALESCE(c.discharge, 0) > 0
               THEN 'claim-conflict'
           ELSE ''
       END AS problem
FROM entries e
LEFT JOIN {s}.fold_heads fh
  ON fh.baseline = e.baseline AND fh.key_kind = e.key_kind
 AND fh.key_name = e.key_name
LEFT JOIN claims c
  ON c.baseline = e.baseline AND c.key_kind = e.key_kind
 AND c.key_name = e.key_name
LEFT JOIN winner w
  ON w.baseline = e.baseline AND w.key_kind = e.key_kind
 AND w.key_name = e.key_name;

CREATE OR REPLACE VIEW {s}.growth_fold AS
SELECT baseline, path, from_bytes, to_bytes, reason, issue
FROM {s}.growth_records
ORDER BY source_file, position;
"""


_REPO_TABLES = {
    "depthdriver": """
CREATE TABLE IF NOT EXISTS {s}.layer_relations (
    from_module TEXT NOT NULL,
    to_module TEXT NOT NULL,
    relation_class TEXT NOT NULL,
    note TEXT,
    PRIMARY KEY (from_module, to_module)
);
""",
}


def apply(conn, repo: str) -> str:
    """Stand the repo's baselines schema up, idempotently.
    Returns the schema name."""
    schema = SCHEMAS[repo]
    kinds = ", ".join(f"'{k}'" for k in _RECORD_KINDS)
    key_kinds = ", ".join(f"'{k}'" for k in _KEY_KINDS)
    with conn.cursor() as cur:
        cur.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        cur.execute(_TABLES.format(s=schema, kinds=kinds, key_kinds=key_kinds))
        cur.execute(
            f"ALTER TABLE {schema}.records "
            "ADD COLUMN IF NOT EXISTS record_json JSON"
        )
        cur.execute(_VIEWS.format(s=schema))
        extra = _REPO_TABLES.get(repo)
        if extra:
            cur.execute(extra.format(s=schema))
    return schema
