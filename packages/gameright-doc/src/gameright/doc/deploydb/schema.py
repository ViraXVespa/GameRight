"""The deployment state's schema (GR #2983; rebuild Step 5): the
signal deployment's state files as typed tables on the shared
PostgreSQL server, in a schema of their own — ``deployment`` —
because the state is neither design data nor layer data (the SQL
Design desk's Step 5 verdict, 2026-12-31).

The modelling follows design §12.2's classification and the desk's
verdict on main's draft:

- One state table per runner family. Each carries the typed face —
  the scalars the file's shape makes load-bearing (cursors and
  progress marks typed, per §12.2) — beside ``document``: the source
  document whole, as JSON (Step 2's form), the fidelity face the
  crossing's deep-equality proof reads back.
- The per-entity maps cross row-per-key, as populations do: the
  reconciler's flags (364 keys), roadmap (392) and landings (3),
  and — the verdict's condition — the Surface Monitor's cursor,
  whose three maps (logs 5,468 keys, outputs 829, agents 1,512)
  stand as ``monitor_cursor_entries`` rows, never as one composed
  document.
- The two watch states (compose, landing) stand in one table keyed
  by watch: two instances of one machinery kind carrying one shape;
  the watch is data, not a schema boundary (the verdict's call).
- The JSONL populations cross row-per-record, each record whole as
  JSON beside its typed key columns and its position in the file.
  ``runtime-records.json`` is JSONL in form under a .json name and
  crosses as records. The file outboxes' records are machinery
  events — no addressee, no ask — and stand in their machinery's
  tables here, not in the layer's deliveries (the verdict's
  concurrence with the draft's reading).

What does not stand here, by the classification: the authored
configuration (deployment.json, desk-map.json, monitor-desks.json,
staffing_pools.json, ingress-modes.json, wiring-spec.json), the two
standing documents (classic-*-standing.json), the updater's trio
(retires with its seating, never imported), and every credential
file (excluded by name, never rows).
"""
from __future__ import annotations

SCHEMA = "deployment"

TABLES = (
    "assigner_state",
    "catchup_state",
    "catchup_status",
    "watch_state",
    "domain_router_state",
    "monitor_cursor_entries",
    "reconciler_cursor",
    "reconciler_status",
    "reconciler_worker_state",
    "reconciler_flags",
    "reconciler_roadmap",
    "reconciler_landings",
    "runtime_cursor",
    "runtime_records",
    "wiring_state",
    "wiring_status",
    "compose_events",
    "landing_events",
    "emissions",
    "reconciler_outbox",
    "script_outbox",
    "trigger_outbox",
)

DDL = """
CREATE SCHEMA IF NOT EXISTS deployment;

CREATE TABLE IF NOT EXISTS deployment.assigner_state (
    cursor BIGINT,
    pending JSON NOT NULL,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.catchup_state (
    env_file TEXT,
    gameright TEXT,
    repos JSON NOT NULL,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.catchup_status (
    at TEXT,
    started_at TEXT,
    result TEXT,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.watch_state (
    watch TEXT PRIMARY KEY,
    version INTEGER,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.domain_router_state (
    resource_watermark DOUBLE PRECISION,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.monitor_cursor_entries (
    map TEXT NOT NULL,
    key TEXT NOT NULL,
    value JSON NOT NULL,
    PRIMARY KEY (map, key)
);
CREATE TABLE IF NOT EXISTS deployment.reconciler_cursor (
    last_seq BIGINT,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.reconciler_status (
    ok BOOLEAN,
    phase TEXT,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.reconciler_worker_state (
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.reconciler_flags (
    flag_key TEXT PRIMARY KEY,
    repo TEXT,
    subject TEXT,
    flag_kind TEXT,
    fired BOOLEAN,
    since DOUBLE PRECISION,
    value JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.reconciler_roadmap (
    roadmap_key TEXT PRIMARY KEY,
    repo TEXT,
    subject TEXT,
    flag_kind TEXT,
    fired BOOLEAN,
    since DOUBLE PRECISION,
    value JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.reconciler_landings (
    landing_key TEXT PRIMARY KEY,
    fired BOOLEAN,
    since DOUBLE PRECISION,
    value JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.runtime_cursor (
    "offset" BIGINT,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.runtime_records (
    position INTEGER PRIMARY KEY,
    agent_id TEXT,
    status TEXT,
    record JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.wiring_state (
    cursor BIGINT,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.wiring_status (
    cursor BIGINT,
    ok BOOLEAN,
    document JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.compose_events (
    position INTEGER PRIMARY KEY,
    repo TEXT,
    pr TEXT,
    transition TEXT,
    record JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.landing_events (
    position INTEGER PRIMARY KEY,
    repo TEXT,
    pr TEXT,
    transition TEXT,
    record JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.emissions (
    position INTEGER PRIMARY KEY,
    actor TEXT,
    desk TEXT,
    worker TEXT,
    kind TEXT,
    emitted_at TEXT,
    record JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.reconciler_outbox (
    position INTEGER PRIMARY KEY,
    kind TEXT,
    record JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.script_outbox (
    position INTEGER PRIMARY KEY,
    actor TEXT,
    record JSON NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment.trigger_outbox (
    position INTEGER PRIMARY KEY,
    door TEXT,
    outcome TEXT,
    actor TEXT,
    record JSON NOT NULL
);
"""


def apply(conn) -> None:
    """Stand the schema and its tables up, idempotently."""
    with conn.cursor() as cur:
        cur.execute(DDL)
