"""Specimens for the deployment crossing (GR #2983): a fixture
tree's classified population crosses into the deployment tables
and reads back deep-equal per class; a tampered row fails the
verification naming its class; the monitor cursor crosses
row-per-key, never as one document.

Runs against the scratch PostgreSQL named by
GAMERIGHT_DEPLOYMENT_DSN when it stands; skips where none does.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from gameright.doc.deploydb import load, schema, store


def _write(root: Path, name: str, data) -> None:
    (root / name).write_text(json.dumps(data), encoding="utf-8")


def _write_lines(root: Path, name: str, records: list) -> None:
    text = "".join(json.dumps(r) + "\n" for r in records)
    (root / name).write_text(text, encoding="utf-8")


def _fixture_tree(root: Path) -> None:
    _write(root, "assigner-state.json", {"cursor": 41, "pending": [{"id": 1}]})
    _write(root, "catchup.json", {"env_file": "/e", "gameright": "/g", "repos": ["o/r"]})
    _write(root, "catchup-status.json", {"at": "t", "started_at": "s", "result": "ok", "repos": {}})
    _write(root, "domain-router-state.json", {"resource_watermark": 1.5})
    _write(root, "reconciler-cursor.json", {"last_seq": 99})
    _write(root, "reconciler-status.json", {"ok": True, "phase": "read", "fired": 0})
    _write(root, "reconciler-worker-state.json", {})
    _write(root, "runtime-cursor.json", {"offset": 7})
    _write(root, "wiring-state.json", {"cursor": 3, "fired": {}})
    _write(root, "wiring-status.json", {"cursor": 3, "ok": True, "events": 2})
    _write(root, "compose-watch.json", {"version": 1, "main": {}, "fired": []})
    _write(root, "landing-watch.json", {"version": 1, "main": {}, "fired": []})
    _write(root, "monitor-cursor.json", {
        "logs": {"a/1.log": 10, "a/2.log": 20},
        "outputs": {"b/1.json": 2.5},
        "agents": {"c1": {"first": 1.0, "last": 2.0, "opened": True}},
    })
    _write(root, "reconciler-flag-state.json", {
        "o/r#12:filing-no-acceptance": {"fired": True, "since": 3.25},
        "o/r#13:spent-link": {"fired": False, "since": 4.5},
    })
    _write(root, "reconciler-roadmap-state.json", {
        "o/r#9:roadmap-uncited": {"fired": True, "since": 1.5},
    })
    _write(root, "reconciler-landing-state.json", {
        "o/r#branch:feat/x:landing-merged-standing": {"fired": True, "since": 9.75},
    })
    _write_lines(root, "runtime-records.json", [
        {"agent_id": "a1", "status": "done", "created_at": "t0", "updated_at": "t1"},
        {"agent_id": "a2", "status": "open", "created_at": "t0", "updated_at": "t2"},
    ])
    _write_lines(root, "compose-events.jsonl", [
        {"repo": "o/r", "pr": "5", "transition": "merged", "head_sha": "abc"},
    ])
    _write_lines(root, "landing-events.jsonl", [])
    _write_lines(root, "emissions.jsonl", [
        {"actor": "main", "desk": "GameRight", "worker": "w1", "kind": "note",
         "emitted_at": "t", "issue_ref": "o/r#1"},
    ])
    _write_lines(root, "reconciler-outbox.jsonl", [{"event": {"x": 1}, "kind": "wake"}])
    _write_lines(root, "script-outbox.jsonl", [{"actor": "main", "event": "run"}])
    _write_lines(root, "trigger-outbox.jsonl", [
        {"door": "doc", "outcome": "fired", "detail": {}, "actor": "wiring"},
    ])


@unittest.skipUnless(
    os.environ.get("GAMERIGHT_DEPLOYMENT_DSN"),
    "no scratch deployment database named",
)
class DeployDbSpecimens(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = store.connect()
        schema.apply(self.conn)
        self.conn.commit()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        _fixture_tree(self.root)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_cross_and_verify_deep_equal(self) -> None:
        with self.conn.transaction():
            counts = load.cross_tree(self.conn, self.root)
        self.assertEqual(counts["monitor-cursor.json"], 4)
        self.assertEqual(counts["reconciler-flag-state.json"], 2)
        self.assertEqual(counts["runtime-records.json"], 2)
        self.assertEqual(counts["landing-events.jsonl"], 0)
        self.assertEqual(load.verify_tree(self.conn, self.root), [])
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT repo, subject, flag_kind, fired FROM "
                "deployment.reconciler_flags ORDER BY flag_key"
            )
            rows = cur.fetchall()
        self.assertEqual(rows[0], ("o/r", "12", "filing-no-acceptance", True))
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM deployment.watch_state"
            )
            self.assertEqual(cur.fetchone()[0], 2)

    def test_tampered_row_fails_naming_its_class(self) -> None:
        with self.conn.transaction():
            load.cross_tree(self.conn, self.root)
            with self.conn.cursor() as cur:
                cur.execute(
                    "UPDATE deployment.monitor_cursor_entries "
                    "SET value = '999' WHERE map = 'logs' AND key = 'a/1.log'"
                )
        failures = load.verify_tree(self.conn, self.root)
        self.assertEqual(len(failures), 1)
        self.assertIn("monitor-cursor.json", failures[0])

    def test_incomplete_population_refuses(self) -> None:
        (self.root / "emissions.jsonl").unlink()
        with self.assertRaises(store.DeployDbError):
            with self.conn.transaction():
                load.cross_tree(self.conn, self.root)


if __name__ == "__main__":
    unittest.main()
