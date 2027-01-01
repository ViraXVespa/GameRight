"""GR #3085's machinery proof: the wiring cycle
seated as a serve-estate cycle — the WiringConsumer's
pass (GR #1768's design, GR #2045's judge) standing
beside the database in the serve's composition, in
GR #3040 leg 6's ear form, the pass's only prior
production standing (a VM runner unit) retired by
leg 7 with no estate standing in its place. The
specimens are the consumer suites' (_4, _16),
re-pinned at the estate grain behaviour for
behaviour: a met condition fires once per standing
(the delivery row and the trigger's success stamp in
one transaction), an unmet one records nothing, a
failed firing stands as a trigger_fires row with the
success stamp unwritten, a malformed standing config
is refused per row beside the pass's firings and
stands refused once per config standing, an unarmed
row stands silent, a watch on a row that does not
stand fires nothing, and the trigger stands as the
grain (a mid-pass failure leaves the first trigger's
firing committed, the failed trigger's work rolled
back, the third unattempted). The verdict watch —
GR #3021's registration form, a pull request's
verdict_settled standing — fires in its own
specimen. Against the seat's own scratch database,
in the domain suites' form."""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
from gameright.signal import domainread, domainschema


REPO = "ViraXVespa/GameRight"

_ARMED = {
    "watch": {"panel": "issues", "repo": REPO, "number": 1768,
              "field": "state", "equals": "closed"},
    "deliver": {"desk": "GameRight", "kind": "wiring.fired",
                "summary": "GameRight#1768 closed"},
}


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class WiringCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3085_test_wiring_cycle"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal.publish.domain_serve import DomainServe

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number,"
            " title, state) VALUES (%s, 1768, 'the watched"
            " issue', 'open') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()

    # -- seeding --

    def _trigger(self, name, config):
        row = self.db.execute(
            "INSERT INTO triggers (name, config)"
            " VALUES (%s, %s) RETURNING id",
            (name, json.dumps(config)),
        ).fetchone()
        self.db.commit()
        return row[0]

    def _close_issue(self):
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (self.issue,))
        self.db.commit()

    def _cycle(self):
        self.db.commit()
        return self.serve.derive_wiring_cycle()

    def _deliveries(self):
        return self.db.execute(
            "SELECT desk, kind, summary, refs"
            " FROM deliveries ORDER BY id").fetchall()

    def _config(self, name):
        row = self.db.execute(
            "SELECT config FROM triggers WHERE name = %s",
            (name,)).fetchone()
        return row[0] if row else None

    def _fires(self, name):
        return self.db.execute(
            "SELECT f.error FROM trigger_fires f"
            " JOIN triggers t ON t.id = f.trigger_id"
            " WHERE t.name = %s ORDER BY f.id", (name,)).fetchall()

    def _last_success(self, name):
        return self.db.execute(
            "SELECT last_success_at FROM triggers"
            " WHERE name = %s", (name,)).fetchone()[0]

    def _conn(self):
        import psycopg

        conn = psycopg.connect(self.dsn)
        self.addCleanup(conn.close)
        return conn

    def _fresh(self, sql, params=()):
        conn = self._conn()
        row = conn.execute(sql, params).fetchone()
        conn.commit()
        return row

    # -- the pass (the _4 specimens) --

    def test_a_wiring_condition_fires_once_per_standing(self):
        self._trigger("issue-closed", _ARMED)
        # The condition unmet: a cycle evaluates it and
        # records nothing.
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(self._deliveries(), [])
        self.assertIsNone(self._last_success("issue-closed"))
        # The condition lands: the firing stands as an
        # outbox row and the trigger's success stamp.
        self._close_issue()
        result = self._cycle()
        self.assertEqual(result.fired, ["issue-closed"])
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, refs = rows[0]
        self.assertEqual((desk, kind), ("GameRight", "wiring.fired"))
        self.assertEqual(refs["trigger"], "issue-closed")
        self.assertTrue(
            refs["source_key"].startswith("wiring:issue-closed:"))
        self.assertIsNotNone(self._last_success("issue-closed"))
        self.assertIn("fired", self._config("issue-closed"))
        # The same standing under another cycle fires
        # nothing again.
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(len(self._deliveries()), 1)

    def test_a_failed_firing_stands_as_a_row(self):
        broken = json.loads(json.dumps(_ARMED))
        broken["deliver"]["desk"] = ""
        self._trigger("issue-closed", broken)
        self._close_issue()
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(len(result.failures), 1)
        self.assertEqual(result.failures[0][0], "issue-closed")
        self.assertIn("empty desk", result.failures[0][1])
        rows = self._fires("issue-closed")
        self.assertEqual(len(rows), 1)
        self.assertIn("empty desk", rows[0][0])
        self.assertEqual(self._deliveries(), [])
        self.assertIsNone(self._last_success("issue-closed"))
        # The refusal stands once per config standing:
        # a later cycle re-records nothing.
        result = self._cycle()
        self.assertEqual(result.failures, [])
        self.assertEqual(len(self._fires("issue-closed")), 1)

    # -- the refusal (the _16 specimens) --

    def test_a_malformed_standing_config_is_refused_per_row(self):
        self._trigger("broken-panel", {
            "watch": {"panel": "mirrors", "repo": REPO, "number": 1,
                      "field": "state", "equals": "closed"},
            "deliver": {"desk": "GameRight"}})
        self._trigger("broken-field", {
            "watch": {"panel": "issues", "repo": REPO, "number": 1768,
                      "field": "posture", "equals": "closed"},
            "deliver": {"desk": "GameRight"}})
        self._trigger("issue-closed", _ARMED)
        self._close_issue()
        # The pass stands whole: the well-formed
        # condition fires beside the two refusals.
        result = self._cycle()
        self.assertEqual(result.fired, ["issue-closed"])
        failed = dict(result.failures)
        self.assertIn("no standing panel", failed["broken-panel"])
        self.assertIn("does not carry", failed["broken-field"])
        self.assertEqual(len(self._fires("broken-panel")), 1)
        self.assertEqual(len(self._fires("broken-field")), 1)
        # The refusal stands stamped on each row.
        self.assertIn("refused", self._config("broken-panel"))
        self.assertIn("refused", self._config("broken-field"))
        # A later cycle re-records neither refusal.
        result = self._cycle()
        self.assertEqual(result.failures, [])
        self.assertEqual(len(self._fires("broken-panel")), 1)
        self.assertEqual(len(self._fires("broken-field")), 1)

    def test_an_unarmed_row_stands_silent(self):
        self._trigger("queue-poller", {})
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(result.failures, [])
        self.assertEqual(self._fires("queue-poller"), [])
        self.assertEqual(self._config("queue-poller"), {})

    def test_a_watch_on_a_row_that_does_not_stand_fires_nothing(self):
        absent = json.loads(json.dumps(_ARMED))
        absent["watch"]["number"] = 9999
        self._trigger("absent-row", absent)
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(result.failures, [])
        self.assertEqual(self._deliveries(), [])
        self.assertIsNone(self._last_success("absent-row"))

    # -- the verdict watch (GR #3021's form) --

    def test_a_verdict_settled_watch_fires(self):
        completed = (
            datetime.now(timezone.utc)
            - timedelta(hours=1)).isoformat()
        checks = {"tests": {
            "state": "completed", "conclusion": "failure",
            "updated_at": completed, "head_sha": ""}}
        self.db.execute(
            "INSERT INTO pull_requests (repository_id,"
            " number, title, state, head, draft, checks)"
            " VALUES (%s, 3081, 'the settled watch', 'open',"
            " 'f46189f89', FALSE, %s)",
            (self.repo, json.dumps(checks)),
        )
        self.db.commit()
        standing = self._fresh(
            "SELECT verdict, verdict_settled"
            " FROM standing_pull_requests WHERE number = 3081")
        self.assertEqual(standing, ("red", True))
        self._trigger("pr-settled-watch", {
            "watch": {"panel": "pull_requests", "repo": REPO,
                      "number": 3081, "field": "verdict_settled",
                      "equals": True},
            "deliver": {"desk": "GameRight", "kind": "pr.settled",
                        "summary": "GameRight#3081 has settled"}})
        result = self._cycle()
        self.assertEqual(result.fired, ["pr-settled-watch"])
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], "pr.settled")
        self.assertIsNotNone(self._last_success("pr-settled-watch"))
        result = self._cycle()
        self.assertEqual(result.fired, [])
        self.assertEqual(len(self._deliveries()), 1)

    # -- the grain --

    def test_wiring_commits_per_trigger(self):
        from gameright.signal.publish.domain_serve_wiring import (
            DomainServeWiring,
        )

        for name in ("cond-a", "cond-b", "cond-c"):
            config = json.loads(json.dumps(_ARMED))
            self._trigger(name, config)
        self._close_issue()
        original = DomainServeWiring._evaluate
        calls = []

        def flaky(serve, result, trigger):
            calls.append(trigger["name"])
            if len(calls) == 2:
                # The second trigger's act writes, then
                # fails: its write stands or falls with
                # its own transaction alone.
                serve._write_db.execute(
                    "INSERT INTO deliveries"
                    " (desk, kind, summary, refs)"
                    " VALUES ('GameRight', 'specimen.marker',"
                    " '', '{}')")
                raise RuntimeError(
                    "the second trigger's act fails")
            return original(serve, result, trigger)

        with mock.patch.object(
                DomainServeWiring, "_evaluate", flaky):
            with self.assertRaises(RuntimeError):
                self.serve.derive_wiring_cycle()
        # Read on a fresh connection: the first
        # trigger's firing stands committed, the
        # second's marker stands rolled back, the
        # third's was never attempted.
        self.assertEqual(
            self._fresh("SELECT count(*) FROM deliveries")[0], 1)
        self.assertEqual(
            self._fresh(
                "SELECT count(*) FROM deliveries"
                " WHERE kind = 'specimen.marker'")[0], 0)
        # A second cycle fires the remainder and
        # dedupes the first trigger's standing firing.
        result = self.serve.derive_wiring_cycle()
        self.assertEqual(
            sorted(result.fired), ["cond-b", "cond-c"])
        self.assertEqual(
            self._fresh("SELECT count(*) FROM deliveries")[0], 3)


if __name__ == "__main__":
    unittest.main()
