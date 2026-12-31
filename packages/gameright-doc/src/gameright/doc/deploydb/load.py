"""The deployment crossing (GR #2983; rebuild Step 5): load a
deployment tree's classified state population into the deployment
tables, and the verification leg that reads the population back and
proves deep-equality of parsed content, file vs rows, per class —
the step's acceptance.

The classification is design §12.2's, fixed in code so the crossing
and the verification read the same population:

- ``STATE_DOCUMENTS`` — state files crossing as one document row in
  their family's table (typed columns beside the whole document).
- ``WATCH_FILES`` — the two watch states, one table keyed by watch.
- ``KEY_MAP_FILES`` — per-entity maps crossing row-per-key: the
  monitor cursor's three maps and the reconciler's three.
- ``RECORD_FILES`` — the JSONL populations, row per record
  (``runtime-records.json`` among them: JSONL in form).
- The classes that never cross stand named in ``NOT_CROSSED`` for
  the record: the authored configuration, the standing documents,
  the updater's trio, the credential files (excluded by name,
  contents never read), the empty delivery-form outboxes, and the
  shadow-run JSONLs (deleted, never imported).
"""
from __future__ import annotations

import json
from pathlib import Path

from . import schema
from .store import DeployDbError


def Json(value):  # noqa: N802 — mirrors psycopg's adapter name
    """psycopg's JSON adapter, imported lazily (the house pattern:
    the handler module imports where no psycopg stands)."""
    from psycopg.types.json import Json as _Json

    return _Json(value)

# filename -> (table, typed columns drawn from the document)
STATE_DOCUMENTS = {
    "assigner-state.json": ("assigner_state", ("cursor", "pending")),
    "catchup.json": ("catchup_state", ("env_file", "gameright", "repos")),
    "catchup-status.json": ("catchup_status", ("at", "started_at", "result")),
    "domain-router-state.json": ("domain_router_state", ("resource_watermark",)),
    "reconciler-cursor.json": ("reconciler_cursor", ("last_seq",)),
    "reconciler-status.json": ("reconciler_status", ("ok", "phase")),
    "reconciler-worker-state.json": ("reconciler_worker_state", ()),
    "runtime-cursor.json": ("runtime_cursor", ("offset",)),
    "wiring-state.json": ("wiring_state", ("cursor",)),
    "wiring-status.json": ("wiring_status", ("cursor", "ok")),
}

# filename -> the watch key its row stands under
WATCH_FILES = {
    "compose-watch.json": "compose",
    "landing-watch.json": "landing",
}

# filename -> (table, key column): the file is one map of key -> value,
# or (for the monitor cursor) a map of map-name -> {key -> value}
KEY_MAP_FILES = {
    "reconciler-flag-state.json": ("reconciler_flags", "flag_key"),
    "reconciler-roadmap-state.json": ("reconciler_roadmap", "roadmap_key"),
    "reconciler-landing-state.json": ("reconciler_landings", "landing_key"),
}

MONITOR_CURSOR = "monitor-cursor.json"

# filename -> (table, typed columns drawn from each record)
RECORD_FILES = {
    "runtime-records.json": ("runtime_records", ("agent_id", "status")),
    "compose-events.jsonl": ("compose_events", ("repo", "pr", "transition")),
    "landing-events.jsonl": ("landing_events", ("repo", "pr", "transition")),
    "emissions.jsonl": ("emissions", ("actor", "desk", "worker", "kind", "emitted_at")),
    "reconciler-outbox.jsonl": ("reconciler_outbox", ("kind",)),
    "script-outbox.jsonl": ("script_outbox", ("actor",)),
    "trigger-outbox.jsonl": ("trigger_outbox", ("door", "outcome", "actor")),
}

#: The classified population that never crosses, named for the
#: record (design §12.2). Credential contents are never read.
NOT_CROSSED = {
    "authored configuration (stays authored)": (
        "deployment.json", "desk-map.json", "monitor-desks.json",
        "staffing_pools.json", "ingress-modes.json", "wiring-spec.json",
    ),
    "standing documents (stay documents)": (
        "classic-DepthDriver-standing.json",
        "classic-WhatDwellsBelow-standing.json",
    ),
    "the updater's trio (retires with its seating, never imported)": (
        "deployment-update.json", "deployment-update-state.json",
        "deployment-update-status.json",
    ),
    "credential files (excluded by name, never rows)": (
        "gameright-signal-app.json", "gameright-signal-app.pem.token.json",
        "critic.token", "cutter.token",
    ),
    "empty delivery-form outboxes (nothing to cross)": (
        "outbox.jsonl", "runtime-outbox.jsonl", "wiring-outbox.jsonl",
    ),
    "shadow-run JSONLs (deleted, never imported)": (
        "script-shadow.jsonl", "script-shadow-prime1.jsonl",
        "script-shadow-prime2.jsonl",
    ),
}


def _read_json(root: Path, name: str):
    path = root / name
    if not path.exists():
        raise DeployDbError(
            f"The classified population is incomplete: {name} does not "
            f"stand in {root}. The crossing loads the standing "
            "population whole or not at all; nothing was written."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def _read_records(root: Path, name: str) -> list:
    path = root / name
    if not path.exists():
        raise DeployDbError(
            f"The classified population is incomplete: {name} does not "
            f"stand in {root}. The crossing loads the standing "
            "population whole or not at all; nothing was written."
        )
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _typed(value):
    """A typed column's value: structures ride as JSON, scalars as-is."""
    return Json(value) if isinstance(value, (dict, list)) else value


def _split_subject_key(key: str):
    """'owner/repo#subject:kind' -> (repo, subject, kind)."""
    head, _, kind = key.rpartition(":")
    repo, _, subject = head.partition("#")
    return (repo or None), (subject or None), (kind or None)


def _fired_since(value):
    if isinstance(value, dict):
        return value.get("fired"), value.get("since")
    return None, None


def cross_tree(conn, root: Path) -> dict:
    """Load the tree's classified population, replacing the tables'."""
    schema.apply(conn)
    counts: dict[str, int] = {}
    with conn.cursor() as cur:
        for table in schema.TABLES:
            cur.execute(f"DELETE FROM deployment.{table}")
        for name, (table, columns) in STATE_DOCUMENTS.items():
            data = _read_json(root, name)
            values = [_typed(data.get(column)) for column in columns]
            all_columns = (*columns, "document")
            marks = ", ".join(["%s"] * len(all_columns))
            quoted = ", ".join(f'"{column}"' for column in all_columns)
            cur.execute(
                f"INSERT INTO deployment.{table} ({quoted}) "
                f"VALUES ({marks})",
                [*values, Json(data)],
            )
            counts[name] = 1
        for name, watch in WATCH_FILES.items():
            data = _read_json(root, name)
            cur.execute(
                "INSERT INTO deployment.watch_state (watch, version, document) "
                "VALUES (%s, %s, %s)",
                (watch, data.get("version"), Json(data)),
            )
            counts[name] = 1
        cursor_doc = _read_json(root, MONITOR_CURSOR)
        entry_rows = [
            (map_name, key, Json(value))
            for map_name, entries in cursor_doc.items()
            for key, value in entries.items()
        ]
        cur.executemany(
            "INSERT INTO deployment.monitor_cursor_entries "
            "(map, key, value) VALUES (%s, %s, %s)",
            entry_rows,
        )
        counts[MONITOR_CURSOR] = len(entry_rows)
        for name, (table, key_column) in KEY_MAP_FILES.items():
            data = _read_json(root, name)
            if table == "reconciler_landings":
                rows = [
                    (key, *_fired_since(value), Json(value))
                    for key, value in data.items()
                ]
                cur.executemany(
                    f"INSERT INTO deployment.{table} "
                    f"({key_column}, fired, since, value) "
                    "VALUES (%s, %s, %s, %s)",
                    rows,
                )
            else:
                rows = [
                    (
                        key,
                        *_split_subject_key(key),
                        *_fired_since(value),
                        Json(value),
                    )
                    for key, value in data.items()
                ]
                cur.executemany(
                    f"INSERT INTO deployment.{table} "
                    f"({key_column}, repo, subject, flag_kind, fired, "
                    "since, value) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    rows,
                )
            counts[name] = len(data)
        for name, (table, columns) in RECORD_FILES.items():
            records = _read_records(root, name)
            all_columns = ("position", *columns, "record")
            marks = ", ".join(["%s"] * len(all_columns))
            quoted = ", ".join(f'"{column}"' for column in all_columns)
            rows = [
                [
                    position,
                    *(
                        _typed(record.get(column))
                        if isinstance(record, dict)
                        else None
                        for column in columns
                    ),
                    Json(record),
                ]
                for position, record in enumerate(records)
            ]
            cur.executemany(
                f"INSERT INTO deployment.{table} "
                f"({quoted}) VALUES ({marks})",
                rows,
            )
            counts[name] = len(records)
    return counts


def _as_parsed(value):
    return json.loads(value) if isinstance(value, str) else value


def verify_tree(conn, root: Path) -> list[str]:
    """Deep-equality per class, file vs rows. Returns the failures."""
    failures: list[str] = []
    with conn.cursor() as cur:
        for name, (table, _columns) in STATE_DOCUMENTS.items():
            expected = _read_json(root, name)
            cur.execute(f"SELECT document FROM deployment.{table}")
            rows = cur.fetchall()
            if len(rows) != 1 or _as_parsed(rows[0][0]) != expected:
                failures.append(f"{name}: the {table} row differs from the file")
        for name, watch in WATCH_FILES.items():
            expected = _read_json(root, name)
            cur.execute(
                "SELECT document FROM deployment.watch_state WHERE watch = %s",
                (watch,),
            )
            row = cur.fetchone()
            if row is None or _as_parsed(row[0]) != expected:
                failures.append(f"{name}: the watch_state row differs from the file")
        expected_cursor = _read_json(root, MONITOR_CURSOR)
        cur.execute("SELECT map, key, value FROM deployment.monitor_cursor_entries")
        rebuilt: dict = {}
        for map_name, key, value in cur.fetchall():
            rebuilt.setdefault(map_name, {})[key] = _as_parsed(value)
        if rebuilt != expected_cursor:
            failures.append(
                f"{MONITOR_CURSOR}: the monitor_cursor_entries rows "
                "differ from the file"
            )
        for name, (table, key_column) in KEY_MAP_FILES.items():
            expected = _read_json(root, name)
            cur.execute(f"SELECT {key_column}, value FROM deployment.{table}")
            rebuilt = {key: _as_parsed(value) for key, value in cur.fetchall()}
            if rebuilt != expected:
                failures.append(f"{name}: the {table} rows differ from the file")
        for name, (table, _columns) in RECORD_FILES.items():
            expected = _read_records(root, name)
            cur.execute(
                f"SELECT record FROM deployment.{table} ORDER BY position"
            )
            rebuilt = [_as_parsed(row[0]) for row in cur.fetchall()]
            if rebuilt != expected:
                failures.append(f"{name}: the {table} rows differ from the file")
    return failures
