from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class LandingConditionsPostgresTests(unittest.TestCase):
    """GR #2535's specimens (leg C): the verdict and
    landing exceptions standing pictured — a
    settled-green armed pull request standing
    unlanded past thirty minutes (pr-green-unlanded),
    a settled red standing unread past the standing
    hour (pr-red-standing, judged in the verdict's
    own form so the transitional facts picture), and
    the composition consumer down while its served
    work waits (consumer-down) — each firing once
    through the reconciler's pass, in the delivery
    family's form. Against one scratch database, in
    the domain suites' form."""

    _scratch = "gr_conditions_test15"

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
        self.db.commit()
        self.repo_id = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.dd_repo_id = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _pr(self, number=2567, *, repo_id=None, state="open",
            head="abc1234", checks=None, opened_ago="3 hours",
            draft=False, armed=None, updated_ago=None):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, opened_at, draft,"
            " armed, updated_at) VALUES (%s, %s, 'a specimen"
            " pull request', %s, %s, %s::jsonb,"
            " clock_timestamp() - %s::interval, %s, %s,"
            " CASE WHEN %s::text IS NULL THEN NULL"
            " ELSE clock_timestamp() - %s::interval END)"
            " RETURNING id",
            (repo_id or self.repo_id, number, state, head,
             json.dumps(checks or {}), opened_ago, draft, armed,
             updated_ago, updated_ago),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _fact(self, *, state="completed", conclusion="success",
              updated_ago="2 hours", head_sha="abc1234"):
        from datetime import datetime, timedelta, timezone

        hours = float(updated_ago.split()[0])
        if updated_ago.endswith("minutes"):
            delta = timedelta(minutes=hours)
        else:
            delta = timedelta(hours=hours)
        updated = datetime.now(timezone.utc) - delta
        return {"state": state, "conclusion": conclusion,
                "updated_at": updated.strftime(
                    "%Y-%m-%dT%H:%M:%SZ"),
                "head_sha": head_sha}

    def _pictured(self, condition):
        return self.db.execute(
            "SELECT row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = %s ORDER BY row_id",
            (condition,),
        ).fetchall()

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self, condition):
        return self.db.execute(
            "SELECT subject, refs FROM wake_entries"
            " WHERE refs ->> 'condition' = %s",
            (condition,),
        ).fetchall()

    # -- pr-green-unlanded --

    def test_a_settled_green_armed_pr_pictures_unlanded(self):
        pr = self._pr(armed=True, checks={
            "tests": self._fact(),
            "prove": self._fact(),
        })
        rows = self._pictured("pr-green-unlanded")
        self.assertEqual([row[0] for row in rows], [pr])
        self.assertIn("GameRight#2567", rows[0][1])
        self._pass()
        wakes = self._wakes("pr-green-unlanded")
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1]["row_id"], pr)
        # The pass fires once: a second pass stands no
        # second wake for the one instance.
        self._pass()
        self.assertEqual(
            len(self._wakes("pr-green-unlanded")), 1)

    def test_a_young_settlement_does_not_picture(self):
        self._pr(armed=True, checks={
            "tests": self._fact(updated_ago="10 minutes"),
        })
        self.assertEqual(self._pictured("pr-green-unlanded"), [])

    def test_an_unarmed_green_does_not_picture(self):
        # The unarmed standing is pr-unarmed's terrain:
        # an unarmed green is a hand's hold, not
        # machinery's miss.
        self._pr(armed=None, checks={"tests": self._fact()})
        self.assertEqual(self._pictured("pr-green-unlanded"), [])

    def test_a_draft_does_not_picture(self):
        self._pr(armed=True, draft=True,
                 checks={"tests": self._fact()})
        self.assertEqual(self._pictured("pr-green-unlanded"), [])

    def test_a_failing_check_does_not_picture_green(self):
        self._pr(armed=True, checks={
            "tests": self._fact(),
            "prove": self._fact(conclusion="failure"),
        })
        self.assertEqual(self._pictured("pr-green-unlanded"), [])

    def test_transitional_facts_picture_green(self):
        # The facts carry no head (the transitional
        # form): the verdict judges them as the row's,
        # and the branch judges in the verdict's form.
        self._pr(armed=True, checks={
            "tests": self._fact(head_sha=""),
        })
        rows = self._pictured("pr-green-unlanded")
        self.assertEqual(len(rows), 1)

    # -- pr-red-standing --

    def test_a_settled_red_pictures_past_the_hour(self):
        pr = self._pr(checks={
            "tests": self._fact(conclusion="failure"),
            "prove": self._fact(),
        })
        rows = self._pictured("pr-red-standing")
        self.assertEqual([row[0] for row in rows], [pr])
        self.assertIn("tests", rows[0][2])
        self._pass()
        self.assertEqual(len(self._wakes("pr-red-standing")), 1)

    def test_a_transitional_red_pictures_here_alone(self):
        # stale-course's aggregate counts only the
        # facts naming the head; a red standing on
        # transitional facts is invisible to it. This
        # branch judges in the verdict's form and
        # pictures it.
        self._pr(checks={
            "tests": self._fact(conclusion="failure",
                                head_sha=""),
        })
        self.assertEqual(self._pictured("stale-course"), [])
        rows = self._pictured("pr-red-standing")
        self.assertEqual(len(rows), 1)

    def test_a_young_red_does_not_picture(self):
        self._pr(checks={
            "tests": self._fact(conclusion="failure",
                                updated_ago="30 minutes"),
        })
        self.assertEqual(self._pictured("pr-red-standing"), [])

    def test_an_unstamped_red_does_not_picture(self):
        fact = self._fact(conclusion="failure")
        fact["updated_at"] = ""
        self._pr(checks={"tests": fact})
        self.assertEqual(self._pictured("pr-red-standing"), [])

    def test_an_unsettled_red_does_not_picture(self):
        self._pr(checks={
            "tests": self._fact(conclusion="failure"),
            "prove": self._fact(state="in_progress",
                                conclusion=None),
        })
        self.assertEqual(self._pictured("pr-red-standing"), [])

    # -- pr-unarmed-composition-owed (GR #2884) --

    def test_the_conjunction_pictures_and_fires_once(self):
        # The PR #3163 shape: an open, non-draft
        # DepthDriver pull request with no arming
        # standing, its head settled red past the
        # standing hour — the branch pictures it,
        # its ground names the owed act, and the
        # reconciler's pass fires the wake once.
        pr = self._pr(repo_id=self.dd_repo_id, armed=False,
                      checks={"tests": self._fact(
                          conclusion="failure")})
        rows = self._pictured("pr-unarmed-composition-owed")
        self.assertEqual([row[0] for row in rows], [pr])
        self.assertIn("the owed act is the arming",
                      rows[0][2])
        self.assertIn("no fold was skipped", rows[0][2])
        self._pass()
        self.assertEqual(
            len(self._wakes("pr-unarmed-composition-owed")),
            1)
        self._pass()
        self.assertEqual(
            len(self._wakes("pr-unarmed-composition-owed")),
            1)

    def test_an_unstated_arming_reads_as_no_arming(self):
        # armed NULL — no record has spoken the
        # arming: the layer's reading is no arming
        # standing, and the conjunction pictures.
        pr = self._pr(repo_id=self.dd_repo_id, armed=None,
                      checks={"tests": self._fact(
                          conclusion="failure")})
        rows = self._pictured("pr-unarmed-composition-owed")
        self.assertEqual([row[0] for row in rows], [pr])

    def test_an_armed_red_does_not_picture_the_conjunction(self):
        self._pr(repo_id=self.dd_repo_id, armed=True,
                 checks={"tests": self._fact(
                     conclusion="failure")})
        self.assertEqual(
            self._pictured("pr-unarmed-composition-owed"), [])

    def test_another_repo_does_not_picture_the_conjunction(self):
        # The served scope is the composition act's
        # own: a GameRight pull request standing in
        # the same facts is pr-red-standing's and
        # pr-unarmed's picture, not this branch's.
        self._pr(armed=False,
                 checks={"tests": self._fact(
                     conclusion="failure")})
        self.assertEqual(
            self._pictured("pr-unarmed-composition-owed"), [])

    def test_a_draft_does_not_picture_the_conjunction(self):
        self._pr(repo_id=self.dd_repo_id, armed=False,
                 draft=True,
                 checks={"tests": self._fact(
                     conclusion="failure")})
        self.assertEqual(
            self._pictured("pr-unarmed-composition-owed"), [])

    def test_a_young_red_does_not_picture_the_conjunction(self):
        self._pr(repo_id=self.dd_repo_id, armed=False,
                 checks={"tests": self._fact(
                     conclusion="failure",
                     updated_ago="30 minutes")})
        self.assertEqual(
            self._pictured("pr-unarmed-composition-owed"), [])

    def test_an_unsettled_red_does_not_picture_the_conjunction(self):
        self._pr(repo_id=self.dd_repo_id, armed=False,
                 checks={
                     "tests": self._fact(conclusion="failure"),
                     "prove": self._fact(
                         state="in_progress", conclusion=None),
                 })
        self.assertEqual(
            self._pictured("pr-unarmed-composition-owed"), [])

    # -- the cured record's shape (GR #2593) --

    def _cured_fact(self, *, suite, run_id, **kw):
        fact = self._fact(**kw)
        fact["started_at"] = fact["updated_at"]
        fact["suite"] = suite
        fact["run_id"] = run_id
        return fact

    def test_twins_picture_red_and_never_green_unlanded(self):
        # The record's cured shape: one name standing
        # in two suites — the older suite's settled
        # failure beside the newer suite's settled
        # green. The verdict judges the failure
        # (the cluster rule: a failure dominates), so
        # the green branch must not picture the pull
        # request as settled green, and the red
        # branch pictures it with the name standing.
        pr = self._pr(armed=True, checks={"tests": {
            "111": self._cured_fact(
                suite=111, run_id=2002, conclusion="failure"),
            "222": self._cured_fact(
                suite=222, run_id=2003, conclusion="success"),
        }})
        self.assertEqual(self._pictured("pr-green-unlanded"), [])
        rows = self._pictured("pr-red-standing")
        self.assertEqual([row[0] for row in rows], [pr])
        self.assertIn("tests", rows[0][2])

    def test_a_cured_green_record_pictures_unlanded(self):
        pr = self._pr(armed=True, checks={
            "tests": {"111": self._cured_fact(
                suite=111, run_id=2002)},
            "prove": {"111": self._cured_fact(
                suite=111, run_id=2003)},
        })
        rows = self._pictured("pr-green-unlanded")
        self.assertEqual([row[0] for row in rows], [pr])

    # -- consumer-down --

    def _serve_heartbeat_stands(self):
        # The layer-alive witness the consumer-down
        # branch reads since Step 6e (GR #2993): the
        # serve's own heartbeat — a samples row inside
        # the branch's freshness bound (300 seconds).
        # The refresh record this fixture stood as
        # before retired whole with the composition.
        self.db.execute("INSERT INTO samples DEFAULT VALUES")
        self.db.commit()

    def test_the_consumer_down_pictures_with_work_waiting(self):
        waiting = self._pr(
            number=3055, repo_id=self.dd_repo_id,
            updated_ago="2 hours")
        self._serve_heartbeat_stands()
        rows = self._pictured("consumer-down")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], waiting)
        self.assertEqual(rows[0][1], "consumer-compose")
        self._pass()
        wakes = self._wakes("consumer-down")
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][0], "consumer-compose")

    def test_a_standing_consumer_does_not_picture(self):
        import psycopg

        self._pr(number=3055, repo_id=self.dd_repo_id,
                 updated_ago="2 hours")
        self._serve_heartbeat_stands()
        holder = psycopg.connect(
            self.dsn, application_name="consumer-compose")
        self.addCleanup(holder.close)
        self.assertEqual(self._pictured("consumer-down"), [])

    def test_no_waiting_work_does_not_picture(self):
        self._pr(number=3055, repo_id=self.dd_repo_id,
                 updated_ago="10 minutes")
        self._serve_heartbeat_stands()
        self.assertEqual(self._pictured("consumer-down"), [])

    def test_a_stale_layer_does_not_picture(self):
        # The serve's heartbeat standing stale: a
        # whole-layer death pictures nothing here.
        self._pr(number=3055, repo_id=self.dd_repo_id,
                 updated_ago="2 hours")
        self.db.execute("DELETE FROM samples")
        self.db.execute(
            "INSERT INTO samples (at)"
            " VALUES (clock_timestamp() - interval '1 hour')")
        self.db.commit()
        self.assertEqual(self._pictured("consumer-down"), [])
