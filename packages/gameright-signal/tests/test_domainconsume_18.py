from __future__ import annotations
"""GR #2926: the landing consumer's lag cure.

The cycle's specimens, against one scratch
database in the domain suites' form: a standing
open row whose settled green verdict stands past
the read layer's lag bound is re-read live once in
the cycle and the board's record landed through
the guarded upsert — a row the record no longer
stands open is cured and never cranked, a row
still standing open and green is cranked as
before, a row inside the bound is never read live
at all, and a failed live read leaves the row to
the crank exactly as it stood.
"""
from domainconsumekit import *  # noqa: F401,F403
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
import json
import os
import unittest
from datetime import datetime, timedelta, timezone

from gameright.signal import domainconsume, domainread, domainschema


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _stamp(ago_seconds):
    moment = datetime.now(timezone.utc) - timedelta(
        seconds=ago_seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _checks(head, *, settled_ago=3600):
    def fact(conclusion="success"):
        return {"state": "completed", "conclusion": conclusion,
                "updated_at": _stamp(settled_ago),
                "head_sha": head}
    return {"tests": fact(), "prove": fact(),
            "changelog-entry": fact()}


def _record(number, *, state="open", head="abc123",
            merged_at=None):
    record = {
        "number": number, "title": "the live record",
        "state": state, "head": {"sha": head},
        "created_at": "2026-12-28T09:00:00Z",
        "updated_at": _stamp(3000),
        "merged_at": merged_at, "draft": False,
    }
    if state == "open":
        record["auto_merge"] = {
            "enabled_by": {"login": "seat"}}
    return record


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class LandingLagCurePostgresTests(unittest.TestCase):
    """GR #2926's specimens: the landing cycle cures
    a stale-open green row from the primary record,
    in the machinery's own course."""

    _scratch = "gr_consume_test18"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self.cranks = []
        self.reads = []
        self.record = None

        def execute(repo, number):
            self.cranks.append((repo, number))
            return True, "watch land: landed"

        def pull_read(repo, number):
            self.reads.append((repo, number))
            return self.record

        listener = psycopg.connect(self.dsn)
        self.consumer = domainconsume.LandingConsumer(
            listener, self.db, execute=execute,
            pull_read=pull_read)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    # -- seeding --

    def _pr(self, number, *, state="open", head="abc123",
            checks=None):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks) VALUES"
            " (%s, %s, %s, %s, %s, %s::jsonb) RETURNING id",
            (self.repo, number, f"PR {number}", state, head,
             json.dumps(checks if checks is not None
                        else _checks(head))),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _state(self, number):
        return self.db.execute(
            "SELECT state FROM pull_requests"
            " WHERE number = %s", (number,)).fetchone()[0]

    def _cycle(self):
        return self.consumer._act([], [])

    # -- specimens --

    def test_a_lagging_row_is_cured_and_never_cranked(self):
        self._pr(2926)
        self.record = _record(
            2926, state="closed", merged_at=_stamp(3000))
        result = self._cycle()
        self.assertEqual(self._state(2926), "merged")
        self.assertEqual(self.cranks, [])
        self.assertEqual(len(result.cured), 1)
        subject, text = result.cured[0]
        self.assertEqual(subject, "ViraXVespa/GameRight#2926")
        self.assertIn("merged", text)
        self.assertEqual(
            self.reads, [("ViraXVespa/GameRight", 2926)])

    def test_a_lagging_row_still_open_live_is_cranked(self):
        self._pr(2927)
        self.record = _record(2927)
        result = self._cycle()
        self.assertEqual(self._state(2927), "open")
        self.assertEqual(
            self.cranks, [("ViraXVespa/GameRight", 2927)])
        self.assertEqual(len(result.cranked), 1)
        self.assertEqual(result.cured, [])

    def test_a_row_inside_the_bound_is_never_read_live(self):
        self._pr(2928, checks=_checks("abc123", settled_ago=60))
        self.record = _record(
            2928, state="closed", merged_at=_stamp(30))
        result = self._cycle()
        self.assertEqual(self.reads, [])
        self.assertEqual(
            self.cranks, [("ViraXVespa/GameRight", 2928)])
        self.assertEqual(result.cured, [])
        self.assertEqual(self._state(2928), "open")

    def test_a_failed_live_read_leaves_the_row_to_the_crank(self):
        self._pr(2929)
        self.record = None
        result = self._cycle()
        self.assertEqual(
            self.cranks, [("ViraXVespa/GameRight", 2929)])
        self.assertEqual(result.cured, [])
        self.assertEqual(self._state(2929), "open")

    def test_a_deduped_lagging_row_is_still_cured(self):
        # The row is cranked on a first cycle whose
        # live read fails; a landing by another hand
        # afterwards leaves the fingerprint unchanged,
        # so the second cycle dedupes — and the cure
        # still reads the row and lands the record.
        self._pr(2930)
        self.record = None
        first = self._cycle()
        self.assertEqual(len(first.cranked), 1)
        self.record = _record(
            2930, state="closed", merged_at=_stamp(3000))
        second = self._cycle()
        self.assertEqual(second.deduped, 1)
        self.assertEqual(len(self.cranks), 1)
        self.assertEqual(len(second.cured), 1)
        self.assertEqual(self._state(2930), "merged")


if __name__ == "__main__":
    unittest.main()
