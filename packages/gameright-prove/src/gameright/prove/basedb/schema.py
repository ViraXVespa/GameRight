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
- standings — the standings derivation (GR #2968), per
  (baseline, key_kind, key_name): the chain's standing figure
  (the fold head's entry's weight), the claimed figure (the
  claims application's weight), and the carry state the
  weekly consolidation act judges from — a raise carried by
  a landing act (its reason one of the two landed carry
  reasons, the closed set standing in the view's definition)
  stands carried, with its issue, until a later chain record
  states a figure at or beyond the carried figure under any
  other reason, or discharges the entry: that record is the
  judgement, and the entry reads judged. An entry a
  discharge claim removes stands with no figures and its
  carry judged by the discharge. A baseline whose fold does
  not stand (a problem on any of its entries) states no
  rows: the derivation states standings only over a fold
  that stands, as its parity oracle (prove.basedb.standings)
  does.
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

CREATE OR REPLACE VIEW {s}.standings AS
WITH RECURSIVE
recs AS (
    SELECT r.digest, r.baseline, r.key_kind, r.key_name, r.kind,
           r.entry, r.is_claim,
           CASE
               WHEN jsonb_typeof((r.entry::jsonb) -> 'raises') = 'array'
                   THEN (r.entry::jsonb) -> 'raises'
               ELSE '[]'::jsonb
           END AS raises
    FROM {s}.records r
    WHERE r.context = 'landed'
),
weights AS (
    SELECT recs.digest,
           CASE
               WHEN recs.key_kind = 'dupe' THEN
                   CASE
                       WHEN jsonb_typeof((recs.entry::jsonb) -> 'paths')
                            = 'array'
                           THEN jsonb_array_length(
                               (recs.entry::jsonb) -> 'paths')
                       ELSE 0
                   END
               WHEN ((recs.entry::jsonb) ->> 'bytes') ~ '^-?[0-9]+$'
                   THEN ((recs.entry::jsonb) ->> 'bytes')::bigint
               ELSE -1
           END AS weight
    FROM recs
),
shared AS (
    SELECT r.digest, r.raises,
           COALESCE(MAX(pl.plen), 0) AS shared_n
    FROM recs r
    LEFT JOIN {s}.record_links l ON l.digest = r.digest
    LEFT JOIN recs p
        ON p.digest = l.after_digest AND p.baseline = r.baseline
    LEFT JOIN LATERAL (
        SELECT COALESCE(
                   MIN(i),
                   LEAST(jsonb_array_length(r.raises),
                         jsonb_array_length(p.raises))
               ) AS plen
        FROM generate_series(
                 0,
                 LEAST(jsonb_array_length(r.raises),
                       jsonb_array_length(p.raises)) - 1
             ) AS i
        WHERE (r.raises -> i) IS DISTINCT FROM (p.raises -> i)
    ) pl ON p.digest IS NOT NULL
    GROUP BY r.digest, r.raises
),
own_events AS (
    SELECT sh.digest, g.seq, sh.raises -> g.seq AS raise
    FROM shared sh
    CROSS JOIN LATERAL generate_series(
        sh.shared_n, jsonb_array_length(sh.raises) - 1
    ) AS g(seq)
),
claims_agg AS (
    SELECT baseline, key_kind, key_name,
           count(*) FILTER (WHERE entry IS NOT NULL) AS standing_n,
           count(*) FILTER (WHERE entry IS NULL) AS discharge_n
    FROM recs
    WHERE is_claim
    GROUP BY 1, 2, 3
),
best_claim AS (
    SELECT DISTINCT ON (r.baseline, r.key_kind, r.key_name)
           r.baseline, r.key_kind, r.key_name, r.digest
    FROM recs r
    JOIN weights w ON w.digest = r.digest
    WHERE r.is_claim AND r.entry IS NOT NULL
    ORDER BY r.baseline, r.key_kind, r.key_name,
             w.weight DESC, r.digest DESC
),
keys AS (
    SELECT baseline, key_kind, key_name FROM {s}.fold_heads
    UNION
    SELECT baseline, key_kind, key_name FROM recs WHERE is_claim
),
entries AS (
    SELECT k.baseline, k.key_kind, k.key_name,
           fh.head_digest, fh.head_entry,
           COALESCE(ca.standing_n, 0) AS standing_n,
           COALESCE(ca.discharge_n, 0) AS discharge_n,
           bc.digest AS claim_digest,
           (COALESCE(ca.standing_n, 0) > 0
            OR (COALESCE(ca.discharge_n, 0) = 0
                AND fh.head_entry IS NOT NULL)) AS is_payload,
           (COALESCE(ca.discharge_n, 0) > 0
            AND COALESCE(ca.standing_n, 0) = 0) AS is_discharge
    FROM keys k
    LEFT JOIN {s}.fold_heads fh
        ON fh.baseline = k.baseline AND fh.key_kind = k.key_kind
       AND fh.key_name = k.key_name
    LEFT JOIN claims_agg ca
        ON ca.baseline = k.baseline AND ca.key_kind = k.key_kind
       AND ca.key_name = k.key_name
    LEFT JOIN best_claim bc
        ON bc.baseline = k.baseline AND bc.key_kind = k.key_kind
       AND bc.key_name = k.key_name
    WHERE NOT EXISTS (
        SELECT 1 FROM {s}.fold_entries fe
        WHERE fe.baseline = k.baseline AND fe.problem <> ''
    )
),
roots AS (
    SELECT e.baseline, e.key_kind, e.key_name,
           CASE WHEN e.is_payload
                    THEN COALESCE(e.claim_digest, e.head_digest)
                ELSE e.head_digest
           END AS root_digest
    FROM entries e
    WHERE (e.is_payload OR e.is_discharge)
),
walk(baseline, key_kind, key_name, stack, visited, emitted, step, done) AS (
    SELECT r.baseline, r.key_kind, r.key_name,
           ARRAY[r.root_digest], ARRAY[r.root_digest],
           NULL::text, 0, false
    FROM roots r
    WHERE r.root_digest IS NOT NULL
    UNION ALL
    SELECT w2.baseline, w2.key_kind, w2.key_name,
           CASE WHEN w2.pred IS NOT NULL
                    THEN ARRAY[w2.pred] || w2.stack
                ELSE w2.stack[2:array_length(w2.stack, 1)]
           END,
           CASE WHEN w2.pred IS NOT NULL
                    THEN w2.visited || w2.pred
                ELSE w2.visited
           END,
           CASE WHEN w2.pred IS NOT NULL THEN NULL ELSE w2.stack[1] END,
           w2.step + 1,
           (w2.pred IS NULL AND array_length(w2.stack, 1) = 1)
    FROM (
        SELECT w.*,
               (SELECT min(l.after_digest)
                  FROM {s}.record_links l
                  JOIN recs p
                    ON p.digest = l.after_digest
                   AND p.baseline = w.baseline
                 WHERE l.digest = w.stack[1]
                   AND NOT (l.after_digest = ANY(w.visited))) AS pred
        FROM walk w
        WHERE NOT w.done
    ) w2
),
emitted AS (
    SELECT baseline, key_kind, key_name, step, emitted AS digest
    FROM walk
    WHERE emitted IS NOT NULL
),
events AS (
    SELECT em.baseline, em.key_kind, em.key_name, em.step, 0 AS seq,
           'remove'::text AS ev_kind,
           NULL::bigint AS to_v, NULL::text AS issue
    FROM emitted em
    JOIN recs r ON r.digest = em.digest
    WHERE r.entry IS NULL AND r.kind = 'remove'
    UNION ALL
    SELECT em.baseline, em.key_kind, em.key_name, em.step, oe.seq,
           CASE WHEN oe.raise ->> 'reason' IN (
                    'carried at landing to the weekly consolidation act: growth beyond the landing''s recorded claims, recorded by the composition act — the weekly act judges the growth',
                    'carried at landing to the weekly consolidation act: growth beyond the landing''s recorded claims, recorded by the reconcile act — the weekly act judges the growth'
                ) THEN 'carry'
                ELSE 'raise'
           END,
           ((oe.raise ->> 'to')::bigint),
           oe.raise ->> 'issue'
    FROM emitted em
    JOIN own_events oe ON oe.digest = em.digest
    WHERE (oe.raise ->> 'to') ~ '^-?[0-9]+$'
),
last_carry AS (
    SELECT DISTINCT ON (ev.baseline, ev.key_kind, ev.key_name)
           ev.baseline, ev.key_kind, ev.key_name,
           ev.step, ev.seq, ev.to_v, ev.issue
    FROM events ev
    WHERE ev.ev_kind = 'carry'
    ORDER BY ev.baseline, ev.key_kind, ev.key_name,
             ev.step DESC, ev.seq DESC
),
carry_state AS (
    SELECT e.baseline, e.key_kind, e.key_name,
           CASE WHEN lc.to_v IS NOT NULL AND NOT COALESCE(j.judged, false)
                    THEN lc.to_v
           END AS carried_to,
           CASE WHEN lc.to_v IS NOT NULL AND NOT COALESCE(j.judged, false)
                    THEN lc.issue
           END AS carried_issue,
           (lc.to_v IS NOT NULL AND COALESCE(j.judged, false)) AS judged
    FROM entries e
    LEFT JOIN last_carry lc
        ON lc.baseline = e.baseline AND lc.key_kind = e.key_kind
       AND lc.key_name = e.key_name
    LEFT JOIN LATERAL (
        SELECT EXISTS (
            SELECT 1 FROM events ev
            WHERE ev.baseline = lc.baseline
              AND ev.key_kind = lc.key_kind
              AND ev.key_name = lc.key_name
              AND (ev.step, ev.seq) > (lc.step, lc.seq)
              AND (ev.ev_kind = 'remove'
                   OR (ev.ev_kind = 'raise' AND ev.to_v >= lc.to_v))
        ) AS judged
    ) j ON lc.to_v IS NOT NULL
    WHERE (e.is_payload OR e.is_discharge)
)
SELECT e.baseline, e.key_kind, e.key_name,
       CASE WHEN e.is_discharge THEN NULL
            WHEN e.head_entry IS NULL THEN NULL
            ELSE hw.weight
       END AS standing_figure,
       CASE WHEN e.is_discharge THEN NULL
            WHEN e.standing_n > 0 THEN cw.weight
            ELSE hw.weight
       END AS claimed_figure,
       CASE WHEN e.is_discharge THEN NULL
            ELSE cs.carried_to
       END AS carried_to,
       CASE WHEN e.is_discharge THEN NULL
            ELSE cs.carried_issue
       END AS carried_issue,
       CASE WHEN e.is_discharge
                 THEN (cs.judged OR cs.carried_to IS NOT NULL)
            ELSE cs.judged
       END AS judged
FROM entries e
LEFT JOIN weights hw ON hw.digest = e.head_digest
LEFT JOIN weights cw ON cw.digest = e.claim_digest
JOIN carry_state cs
    ON cs.baseline = e.baseline AND cs.key_kind = e.key_kind
   AND cs.key_name = e.key_name
WHERE (e.is_payload OR e.is_discharge);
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
