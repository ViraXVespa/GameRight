"""The standings derivation (GR #2968): each entry's standing
in the weekly consolidation act's terms, derived from the
records — a landing's carried raise stands carried until a
later record judges it, and the firing's classification reads
from the derived row.

The pure specimens run anywhere; the rows specimens run
against a scratch PostgreSQL the caller names through
GAMERIGHT_TEST_POSTGRES_DSN (the one DSN form, GR #2632),
in test_basedb's form. The view specimens judge the
schema's standings view against this derivation — the
parity oracle's office, on the SQL Design desk's verdict
on GR #2968: the act reads the view; the oracle proves it.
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

from gameright.prove.basedb.standings import CARRY_REASONS, classify, derive
from gameright.prove.baselinerecords.record import record_digest, record_filename

REL = "design/file-cap-baseline.json"
CHAINING, REDERIVE = CARRY_REASONS


def _raise(from_, to, reason, issue):
    return {"from": from_, "to": to, "reason": reason, "issue": issue}


def _record(kind, path, bytes_, raises=(), after=None, claim=False):
    record = {
        "baseline": REL,
        "kind": kind,
        "key": {"path": path},
        "entry": {"path": path, "bytes": bytes_, "raises": list(raises)},
    }
    if after is not None:
        record["after"] = after
    return record


def _named(records):
    return [(record_filename(r), r) for r in records]


class StandingsDeriveTests(unittest.TestCase):
    def test_a_banked_entry_stands_within_claim(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        rows = derive(_named([bank]), REL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["standing_figure"], 100)
        self.assertEqual(row["claimed_figure"], 100)
        self.assertIsNone(row["carried_to"])
        self.assertFalse(row["judged"])
        self.assertEqual(classify(row, 100), "within claim")
        self.assertEqual(classify(row, 90), "within claim")
        self.assertEqual(classify(row, 101), "over")
        self.assertEqual(classify(row, None), "within claim")

    def test_a_landing_carry_stands_carried(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)],
        )
        rows = derive(_named([bank, carry]), REL)
        row = rows[0]
        self.assertEqual(row["carried_to"], 150)
        self.assertEqual(row["carried_issue"], "#123")
        self.assertFalse(row["judged"])
        self.assertEqual(classify(row, 150), "carried")
        self.assertEqual(classify(row, None), "carried")

    def test_the_reconcile_carry_reason_reads_as_a_carry(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            140,
            raises=[_raise(100, 140, REDERIVE, "#124")],
            after=[record_digest(bank)],
        )
        row = derive(_named([bank, carry]), REL)[0]
        self.assertEqual(row["carried_to"], 140)

    def test_a_later_record_at_the_carried_figure_judges_it(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)],
        )
        history = [
            _raise(100, 150, CHAINING, "#123"),
            _raise(150, 150, "the weekly act banks the carried growth", "#2809"),
        ]
        judged = _record(
            "bank",
            "a.py",
            150,
            raises=history,
            after=[record_digest(carry)],
        )
        row = derive(_named([bank, carry, judged]), REL)[0]
        self.assertIsNone(row["carried_to"])
        self.assertTrue(row["judged"])
        self.assertEqual(classify(row, None), "judged")
        self.assertEqual(classify(row, 150), "within claim")
        self.assertEqual(classify(row, 151), "over")

    def test_a_record_beyond_the_carry_judges_it_too(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)],
        )
        history = [
            _raise(100, 150, CHAINING, "#123"),
            _raise(150, 175, "growth the act banks on its own measure", "#2809"),
        ]
        beyond = _record(
            "bank",
            "a.py",
            175,
            raises=history,
            after=[record_digest(carry)],
        )
        row = derive(_named([bank, carry, beyond]), REL)[0]
        self.assertIsNone(row["carried_to"])
        self.assertTrue(row["judged"])

    def test_a_second_carry_after_a_judgement_stands_carried(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)],
        )
        history = [
            _raise(100, 150, CHAINING, "#123"),
            _raise(150, 150, "the weekly act banks the carried growth", "#2809"),
        ]
        judged = _record(
            "bank", "a.py", 150, raises=history, after=[record_digest(carry)]
        )
        history2 = history + [_raise(150, 190, CHAINING, "#125")]
        carry2 = _record(
            "raise",
            "a.py",
            190,
            raises=history2,
            after=[record_digest(judged)],
        )
        row = derive(_named([bank, carry, judged, carry2]), REL)[0]
        self.assertEqual(row["carried_to"], 190)
        self.assertEqual(row["carried_issue"], "#125")
        self.assertFalse(row["judged"])

    def test_a_governing_claim_carries_its_own_history(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        claim = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
        )
        row = derive(_named([bank, claim]), REL)[0]
        self.assertEqual(row["claimed_figure"], 150)
        self.assertEqual(row["standing_figure"], 100)
        self.assertEqual(row["carried_to"], 150)

    def test_a_discharge_claim_judges_the_carry_it_removes(self) -> None:
        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)],
        )
        discharge = {
            "baseline": REL,
            "kind": "remove",
            "key": {"path": "a.py"},
            "entry": None,
        }
        rows = derive(_named([bank, carry, discharge]), REL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertIsNone(row["claimed_figure"])
        self.assertIsNone(row["carried_to"])
        self.assertTrue(row["judged"])


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class StandingsRowsTests(unittest.TestCase):
    """The derivation over the database's rows states the
    same standings as over the files' records — the parity
    the office's acceptance reads."""

    def setUp(self) -> None:
        from gameright.prove.basedb import schema as basedb_schema

        self.conn = psycopg.connect(DSN, autocommit=True)
        self.schema = basedb_schema.SCHEMAS["gameright"]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "design").mkdir(parents=True)

    def tearDown(self) -> None:
        self.conn.execute(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE")
        self.conn.close()
        self.tmp.cleanup()

    def _write(self, record: dict) -> None:
        folder = self.root / "state" / "baseline-records" / "file-cap-baseline"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / record_filename(record)).write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )

    def test_rows_state_the_files_standings(self) -> None:
        from gameright.prove.basedb import load as basedb_load
        from gameright.prove.basedb.standings import standings_for_baseline
        from gameright.prove.baselinerecords.record import _record_files_in
        import json as _json

        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)],
        )
        plain = _record("bank", "b.py", 40, after=[])
        records = [bank, carry, plain]
        for record in records:
            self._write(record)
        with self.conn.transaction():
            basedb_load.cross_tree(self.conn, "gameright", self.root)
        from_rows = standings_for_baseline(self.conn, "gameright", REL)
        files = _record_files_in(self.root, REL)
        from_files = derive(
            [
                (p.name, _json.loads(p.read_text(encoding="utf-8")))
                for p in files
            ],
            REL,
        )
        self.assertEqual(from_rows, from_files)
        by_name = {row["key_name"]: row for row in from_rows}
        self.assertEqual(by_name["a.py"]["carried_to"], 150)
        self.assertIsNone(by_name["b.py"]["carried_to"])


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class StandingsViewTests(unittest.TestCase):
    """The standings view states the same rows as the
    derivation in prove code, over the same records — the
    oracle judging the view, shape by shape, including the
    resolve record's multi-parent walk and the fork the
    fold refuses."""

    def setUp(self) -> None:
        from gameright.prove.basedb import schema as basedb_schema

        self.conn = psycopg.connect(DSN, autocommit=True)
        self.schema = basedb_schema.SCHEMAS["gameright"]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE")
        basedb_schema.apply(self.conn, "gameright")

    def tearDown(self) -> None:
        self.conn.execute(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE")
        self.conn.close()

    def _view_rows(self, rel: str) -> list[dict]:
        rows = self.conn.execute(
            f"""SELECT baseline, key_kind, key_name, standing_figure,
                       claimed_figure, carried_to, carried_issue, judged
                FROM {self.schema}.standings WHERE baseline = %s""",
            (rel,),
        ).fetchall()
        return [
            {
                "baseline": baseline,
                "key_kind": key_kind,
                "key_name": key_name,
                "standing_figure": standing,
                "claimed_figure": claimed,
                "carried_to": carried_to,
                "carried_issue": carried_issue,
                "judged": judged,
            }
            for baseline, key_kind, key_name, standing, claimed, carried_to, carried_issue, judged in rows
        ]

    def _assert_view_states_the_oracle(self, rel: str, records) -> None:
        from gameright.prove.basedb import store as basedb_store

        for record in records:
            basedb_store.insert_record(
                self.conn, "gameright", rel, record, "landed"
            )
        self.conn.commit()
        oracle = derive(_named(records), rel)
        view = self._view_rows(rel)
        by_key = lambda row: (row["key_kind"], row["key_name"])
        self.assertEqual(sorted(oracle, key=by_key), sorted(view, key=by_key))

    def test_the_view_states_the_oracle(self) -> None:
        def rec(kind, path, bytes_, raises=(), after=None, rel="view-bank"):
            record = {
                "baseline": rel,
                "kind": kind,
                "key": {"path": path},
                "entry": {
                    "path": path,
                    "bytes": bytes_,
                    "raises": list(raises),
                },
            }
            if after is not None:
                record["after"] = after
            return record

        bank = rec("bank", "a.py", 100, after=[])
        self._assert_view_states_the_oracle("view-bank", [bank])

        bank = rec("bank", "a.py", 100, after=[], rel="view-carry")
        carry = rec(
            "raise", "a.py", 150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)], rel="view-carry",
        )
        self._assert_view_states_the_oracle("view-carry", [bank, carry])

        history = [
            _raise(100, 150, CHAINING, "#123"),
            _raise(150, 150, "the weekly act banks the carried growth", "#2809"),
        ]
        bank = rec("bank", "a.py", 100, after=[], rel="view-judged")
        carry = rec(
            "raise", "a.py", 150, raises=history[:1],
            after=[record_digest(bank)], rel="view-judged",
        )
        judged = rec(
            "bank", "a.py", 150, raises=history,
            after=[record_digest(carry)], rel="view-judged",
        )
        self._assert_view_states_the_oracle(
            "view-judged", [bank, carry, judged]
        )

        bank = rec("bank", "a.py", 100, after=[], rel="view-claim")
        claim = rec(
            "raise", "a.py", 150,
            raises=[_raise(100, 150, CHAINING, "#123")], rel="view-claim",
        )
        self._assert_view_states_the_oracle("view-claim", [bank, claim])

        bank = rec("bank", "a.py", 100, after=[], rel="view-discharge")
        carry = rec(
            "raise", "a.py", 150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)], rel="view-discharge",
        )
        discharge = {
            "baseline": "view-discharge",
            "kind": "remove",
            "key": {"path": "a.py"},
            "entry": None,
        }
        self._assert_view_states_the_oracle(
            "view-discharge", [bank, carry, discharge]
        )

        bank = rec("bank", "a.py", 100, after=[], rel="view-resolve")
        side_a = rec(
            "raise", "a.py", 150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)], rel="view-resolve",
        )
        side_b = rec(
            "raise", "a.py", 130,
            raises=[_raise(100, 130, "growth banked by hand", "#9")],
            after=[record_digest(bank)], rel="view-resolve",
        )
        resolve = rec(
            "resolve", "a.py", 150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=sorted([record_digest(side_a), record_digest(side_b)]),
            rel="view-resolve",
        )
        self._assert_view_states_the_oracle(
            "view-resolve", [bank, side_a, side_b, resolve]
        )

        bank = rec("bank", "a.py", 100, after=[], rel="view-fork")
        head_a = rec(
            "raise", "a.py", 150,
            after=[record_digest(bank)], rel="view-fork",
        )
        head_b = rec(
            "raise", "a.py", 160,
            after=[record_digest(bank)], rel="view-fork",
        )
        self._assert_view_states_the_oracle(
            "view-fork", [bank, head_a, head_b]
        )


@unittest.skipUnless(DSN and HAVE_DRIVER, "no scratch PostgreSQL named")
class StandingsReadTests(unittest.TestCase):
    """The baselines read over a crossed tree names the
    carried raises standing for the weekly act — the office's
    repoint of the act's judgement read (GR #2968) — as
    records, and the naming does not fail the read."""

    def setUp(self) -> None:
        import subprocess

        from gameright.prove.basedb import schema as basedb_schema

        self.conn = psycopg.connect(DSN, autocommit=True)
        self.schema = basedb_schema.SCHEMAS["gameright"]
        self.conn.execute(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "design").mkdir(parents=True)

        def git(*args: str) -> None:
            subprocess.run(
                ["git", "-C", str(self.root), *args],
                check=True,
                capture_output=True,
                text=True,
            )

        git("init", "-b", "main")
        git("config", "user.email", "specimen@example.com")
        git("config", "user.name", "Specimen")
        git(
            "remote",
            "add",
            "origin",
            "https://github.com/ViraXVespa/GameRight.git",
        )
        bank = _record("bank", "a.py", 100, after=[])
        carry = _record(
            "raise",
            "a.py",
            150,
            raises=[_raise(100, 150, CHAINING, "#123")],
            after=[record_digest(bank)],
        )
        folder = self.root / "state" / "baseline-records" / "file-cap-baseline"
        folder.mkdir(parents=True)
        for record in (bank, carry):
            (folder / record_filename(record)).write_text(
                json.dumps(record, indent=2) + "\n", encoding="utf-8"
            )
        (self.root / REL).write_text(
            json.dumps([{"path": "a.py", "bytes": 150}], indent=2) + "\n",
            encoding="utf-8",
        )
        git("add", "-A")
        git("commit", "-m", "standing records")
        self._saved_dsn = os.environ.get("GAMERIGHT_BASELINES_DSN")
        os.environ["GAMERIGHT_BASELINES_DSN"] = DSN

    def tearDown(self) -> None:
        if self._saved_dsn is None:
            os.environ.pop("GAMERIGHT_BASELINES_DSN", None)
        else:
            os.environ["GAMERIGHT_BASELINES_DSN"] = self._saved_dsn
        self.conn.execute(f"DROP SCHEMA IF EXISTS {self.schema} CASCADE")
        self.conn.close()
        self.tmp.cleanup()

    def test_the_read_names_the_carried_raise(self) -> None:
        from gameright.prove.basedb import load as basedb_load
        from gameright.prove.baselinereport.baselines import baselines_report

        with self.conn.transaction():
            basedb_load.cross_tree(self.conn, "gameright", self.root)
        folder = self.root / "state" / "baseline-records"
        for path in folder.rglob("*.json"):
            path.unlink()
        found = baselines_report(self.root)
        carried_lines = [
            line for line in found.lines if "carried raise(s) stand" in line
        ]
        self.assertEqual(len(carried_lines), 1)
        self.assertIn("a.py carried to 150 by #123", carried_lines[0])
        self.assertEqual(found.fields.get("file_cap_carried"), 1)


if __name__ == "__main__":
    unittest.main()
