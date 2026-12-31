"""The baselines' database form (GR #2976): the crossing loads a
tree's record population into its repo schema, and the fold read
from the views states the same payload, the same heads, and the
same refusals as the file form's fold over the same tree.

Runs against a scratch PostgreSQL the caller names through
GAMERIGHT_TEST_POSTGRES_DSN (the one DSN form, GR #2632); each
specimen crosses into a fresh schema pair it drops afterwards.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

try:
    import psycopg

    HAVE_DRIVER = True
except ImportError:
    HAVE_DRIVER = False

DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN")

if HAVE_DRIVER:
    from gameright.prove.basedb import fold as basedb_fold
    from gameright.prove.basedb import load as basedb_load
    from gameright.prove.basedb import schema as basedb_schema
    from gameright.prove.baselinerecords.entry import fold_baseline
    from gameright.prove.baselinerecords.record import (
        record_digest,
        record_filename,
    )

REL = "design/file-cap-baseline.json"
REPO = "gameright"


def _write_record(root: Path, record: dict) -> None:
    folder = root / "state" / "baseline-records" / "file-cap-baseline"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / record_filename(record)).write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )


def _bank(path: str, bytes_: int, after=None) -> dict:
    record = {
        "baseline": REL,
        "kind": "bank",
        "key": {"path": path},
        "entry": {"path": path, "bytes": bytes_},
    }
    if after is not None:
        record["after"] = after
    return record


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class BaseDbFoldTests(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = psycopg.connect(DSN, autocommit=True)
        schema = basedb_schema.SCHEMAS[REPO]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "design").mkdir(parents=True)

    def tearDown(self) -> None:
        schema = basedb_schema.SCHEMAS[REPO]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        self.conn.close()
        self.tmp.cleanup()

    def _cross(self) -> None:
        with self.conn.transaction():
            basedb_load.cross_tree(self.conn, REPO, self.root)

    def test_chain_and_claim_fold_matches_the_file_form(self) -> None:
        first = _bank("a.py", 10)
        second = _bank("a.py", 12, after=[record_digest(first)])
        claim = _bank("b.py", 7)
        for record in (first, second, claim):
            _write_record(self.root, record)
        self._cross()
        payload, heads, problem = basedb_fold.fold_payload(self.conn, REPO, REL)
        f_payload, f_heads, f_problem = fold_baseline(self.root, REL)
        self.assertEqual(problem, "")
        self.assertEqual(f_problem, "")
        self.assertEqual(payload, f_payload)
        self.assertEqual(heads, f_heads)
        # The claim governs its entry until the landing chains it:
        # a.py states the claim's 10, not its chain head's 12 —
        # the file form's semantics, carried whole.
        self.assertEqual(
            payload,
            [
                {"path": "a.py", "bytes": 10},
                {"path": "b.py", "bytes": 7},
            ],
        )

    def test_a_fork_refuses_in_both_forms(self) -> None:
        first = _bank("a.py", 10)
        left = _bank("a.py", 11, after=[record_digest(first)])
        right = _bank("a.py", 13, after=[record_digest(first)])
        for record in (first, left, right):
            _write_record(self.root, record)
        self._cross()
        _payload, _heads, problem = basedb_fold.fold_payload(self.conn, REPO, REL)
        _fp, _fh, f_problem = fold_baseline(self.root, REL)
        self.assertIn("fork", problem)
        self.assertIn("fork", f_problem)

    def test_a_claim_conflict_refuses(self) -> None:
        standing = _bank("a.py", 10)
        discharge = {
            "baseline": REL,
            "kind": "remove",
            "key": {"path": "a.py"},
            "entry": None,
        }
        for record in (standing, discharge):
            _write_record(self.root, record)
        self._cross()
        _payload, _heads, problem = basedb_fold.fold_payload(self.conn, REPO, REL)
        self.assertIn("cannot both stand", problem)

    def test_layer_relations_render_byte_exact(self) -> None:
        entries = [
            {"from": "depthdriver.a", "to": "depthdriver.data",
             "class": "machinery->store"},
            {"from": "depthdriver.b", "to": "depthdriver.core",
             "class": "consumer->store", "note": "a noted exception"},
        ]
        (self.root / "design" / "layer-baseline.json").write_text(
            json.dumps({"entries": entries}, indent=2) + "\n",
            encoding="utf-8",
        )
        dd_schema = basedb_schema.SCHEMAS["depthdriver"]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {dd_schema} CASCADE")
        try:
            with self.conn.transaction():
                basedb_schema.apply(self.conn, "depthdriver")
                result = basedb_load.cross_layer(
                    self.conn, "depthdriver", self.root
                )
            self.assertEqual(result, {"layer": 2})
            rendered = basedb_fold.layer_payload(self.conn, "depthdriver")
            self.assertEqual(rendered, entries)
            self.assertEqual(
                basedb_fold.layer_text(rendered),
                json.dumps({"entries": entries}, indent=2) + "\n",
            )
        finally:
            self.conn.execute(f"DROP SCHEMA IF EXISTS {dd_schema} CASCADE")

    def test_growth_renders_the_ledgers_byte_form(self) -> None:
        folder = self.root / "design" / "baseline-growth.d"
        folder.mkdir(parents=True)
        entries = [
            {
                "baseline": REL,
                "path": "x.py",
                "from": 1,
                "to": 2,
                "reason": "first",
                "issue": "#1",
            },
            {
                "baseline": REL,
                "from": 3,
                "issue": "#2",
                "path": "y.py",
                "reason": "second",
                "to": 4,
            },
        ]
        (folder / "0001-a.json").write_text(
            json.dumps(entries, indent=2) + "\n", encoding="utf-8"
        )
        self._cross()
        payload = basedb_fold.growth_payload(self.conn, REPO)
        self.assertEqual(payload, entries)
        self.assertEqual(
            basedb_fold.growth_text(payload),
            "[\n"
            + ",\n".join(json.dumps(e, ensure_ascii=False) for e in entries)
            + "\n]\n",
        )


def _git(root: Path, *args: str) -> None:
    import subprocess

    subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
    )


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class BaseDbRepointTests(unittest.TestCase):
    """The repoint (GR #2976 PR-2): the record acts run on
    rows — a save banks claims under its branch's context,
    the fold reads the claimed form back, and the landing
    act chains a merged branch's claims into 'landed' — with
    no record files written, and the views stating the same
    fold the acts state."""

    def setUp(self) -> None:
        self.conn = psycopg.connect(DSN, autocommit=True)
        schema = basedb_schema.SCHEMAS[REPO]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "design").mkdir(parents=True)
        _git(self.root, "init", "-b", "main")
        _git(self.root, "config", "user.email", "specimen@example.com")
        _git(self.root, "config", "user.name", "Specimen")
        _git(
            self.root,
            "remote",
            "add",
            "origin",
            "https://github.com/ViraXVespa/GameRight.git",
        )
        first = _bank("a.txt", 100, after=[])
        second = {
            "baseline": REL,
            "kind": "raise",
            "key": {"path": "a.txt"},
            "after": [record_digest(first)],
            "entry": {"path": "a.txt", "bytes": 120},
        }
        _write_record(self.root, first)
        _write_record(self.root, second)
        payload, _heads, problem = fold_baseline(self.root, REL)
        assert not problem and payload == [{"path": "a.txt", "bytes": 120}]
        (self.root / REL).write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-m", "standing records")
        self._saved_dsn = os.environ.get("GAMERIGHT_BASELINES_DSN")
        os.environ["GAMERIGHT_BASELINES_DSN"] = DSN

    def tearDown(self) -> None:
        if self._saved_dsn is None:
            os.environ.pop("GAMERIGHT_BASELINES_DSN", None)
        else:
            os.environ["GAMERIGHT_BASELINES_DSN"] = self._saved_dsn
        schema = basedb_schema.SCHEMAS[REPO]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        self.conn.close()
        self.tmp.cleanup()

    def _record_files(self) -> list[Path]:
        folder = self.root / "state" / "baseline-records"
        return sorted(folder.rglob("*.json")) if folder.is_dir() else []

    def test_claim_chain_cycle_over_rows(self) -> None:
        from gameright.prove.baselinerecords.append import append_claims
        from gameright.prove.baselinerecords.chain import chain_claims
        from gameright.prove.baselinerecords.entry import claims_standing

        with self.conn.transaction():
            basedb_load.cross_tree(self.conn, REPO, self.root)
        for path in self._record_files():
            path.unlink()
        payload, _heads, problem = fold_baseline(self.root, REL)
        self.assertEqual(problem, "")
        self.assertEqual(payload, [{"path": "a.txt", "bytes": 120}])

        _git(self.root, "checkout", "-b", "specimen")
        written, problem = append_claims(
            self.root, REL, [{"path": "a.txt", "bytes": 150}]
        )
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        self.assertEqual(self._record_files(), [])
        claims, problem = claims_standing(self.root, REL)
        self.assertEqual(problem, "")
        self.assertEqual(len(claims), 1)
        payload, _heads, problem = fold_baseline(self.root, REL)
        self.assertEqual(payload, [{"path": "a.txt", "bytes": 150}])

        _git(self.root, "checkout", "main")
        _git(self.root, "merge", "--no-ff", "specimen", "-m", "land it")
        written, problem = chain_claims(self.root, REL)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        claims, problem = claims_standing(self.root, REL)
        self.assertEqual(claims, [])
        payload, _heads, problem = fold_baseline(self.root, REL)
        self.assertEqual(payload, [{"path": "a.txt", "bytes": 150}])
        view_payload, _view_heads, view_problem = basedb_fold.fold_payload(
            self.conn, REPO, REL
        )
        self.assertEqual(view_problem, "")
        self.assertEqual(view_payload, payload)

    def test_write_refuses_when_the_database_cannot_be_reached(self) -> None:
        from gameright.prove.baselinerecords.append import append_claims

        with self.conn.transaction():
            basedb_load.cross_tree(self.conn, REPO, self.root)
        for path in self._record_files():
            path.unlink()
        os.environ["GAMERIGHT_BASELINES_DSN"] = (
            "postgresql://postgres@127.0.0.1:1/none"
        )
        written, problem = append_claims(
            self.root, REL, [{"path": "a.txt", "bytes": 150}]
        )
        self.assertEqual(written, [])
        self.assertIn("baselines database", problem)
        payload, _heads, problem = fold_baseline(self.root, REL)
        self.assertEqual((payload, problem), (None, ""))


if __name__ == "__main__":
    unittest.main()
