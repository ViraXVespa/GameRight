"""GR #3040 leg 7's machinery proof: the landing
cycle seated as a serve-estate cycle — the landing
consumer's cycle (GR #2188, with DD #3131's
post-merge leg and GR #2926's lag cure) standing
beside the database in the serve's composition, the
landed consumer class deleted on the Author's
ruling. The specimens are the consumer suites'
(_11, _18, the post-merge leg's, the machinery
identity wiring's), re-pinned at the estate grain
behaviour for behaviour: the cycle cranks the
standing landing act once per standing green
ground through an injected act performance, gates
on the read layer's verdict, closes its judging
transaction before any crank runs, cures a lagging
row from the live record, runs the post-merge leg
over the standing repos' grounds through injected
ground and assignment seams, carries the estate's
machinery identity into the assignment performance,
and stands under the serve's own lifecycle — its
ear on the wake and domain channels, its stand-up
re-read cranking the ground that stood while no
serve stood. Against the seat's own scratch
database, in the domain suites' form."""
from __future__ import annotations

import json
import os
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


def _checks(head, *, tests="success", prove="success",
            changelog="success", settled_ago=None):
    def fact(conclusion, status="completed"):
        updated = "2026-12-27T10:00:00Z"
        if settled_ago is not None:
            moment = (datetime.now(timezone.utc)
                      - timedelta(seconds=settled_ago))
            updated = moment.strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"state": status, "conclusion": conclusion,
                "updated_at": updated, "head_sha": head}
    return {"tests": fact(tests), "prove": fact(prove),
            "changelog-entry": fact(changelog)}


def _record(number, *, state="open", head="abc123",
            merged_at=None):
    record = {
        "number": number, "title": "the live record",
        "state": state, "head": {"sha": head},
        "created_at": "2026-12-28T09:00:00Z",
        "updated_at": "2026-12-28T10:00:00Z",
        "merged_at": merged_at, "draft": False,
    }
    if state == "open":
        record["auto_merge"] = {
            "enabled_by": {"login": "seat"}}
    return record


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class LandingCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3040_test_landing_cycle"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema
        from gameright.signal.publish.domain_serve import DomainServe

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.addCleanup(self.db.close)
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)
        self.cranks = []
        self.answer = (True, "watch land: landed")
        self.reads = []
        self.record = None

    # -- the cycle's seams, in the consumer
    #    specimens' form --

    def _execute(self, repo, number):
        self.cranks.append((repo, number))
        return self.answer

    def _pull_read(self, repo, number):
        self.reads.append((repo, number))
        return self.record

    def _cycle(self):
        # The lag cure's live read is doubled as a
        # failed read where a test does not plant one
        # (GR #2926): the grounds are the layer's own
        # rows, and the cure degrades to the record's
        # own word — the crank's course is the
        # standing one.
        return self.serve.derive_landing_cycle(
            execute=self._execute,
            pull_read=self._pull_read)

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

    # -- the judging pass (the _11 specimens) --

    def test_a_green_open_pr_is_cranked_once(self):
        self._pr(2200)
        result = self._cycle()
        self.assertEqual(
            self.cranks, [("ViraXVespa/GameRight", 2200)])
        self.assertEqual(len(result.cranked), 1)
        again = self._cycle()
        self.assertEqual(len(self.cranks), 1)
        self.assertEqual(again.deduped, 1)

    def test_the_judging_pass_closes_before_any_crank(self):
        # GR #2240: the cycle's judging reads are one
        # transaction, closed before an execution runs
        # — in the estate the read stands on the
        # serve's write connection, and the crank's
        # performance finds it idle, as the consumer's
        # performance found its acting connection.
        from psycopg.pq import TransactionStatus

        seen = []

        def execute(repo, number):
            seen.append(
                self.serve._write_db.info.transaction_status)
            return True, "watch land: landed"

        self._pr(2207)
        result = self.serve.derive_landing_cycle(
            execute=execute, pull_read=self._pull_read)
        self.assertEqual(len(result.cranked), 1)
        self.assertEqual(seen, [TransactionStatus.IDLE])
        self.assertEqual(
            self.serve._write_db.info.transaction_status,
            TransactionStatus.IDLE)

    def test_a_red_pr_is_not_cranked(self):
        self._pr(2201, checks=_checks("abc123", tests="failure"))
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 1)

    def test_an_unsettled_pr_is_not_cranked(self):
        checks = _checks("abc123")
        checks["prove"] = {"state": "in_progress",
                           "conclusion": None,
                           "updated_at": "2026-12-27T10:00:00Z",
                           "head_sha": "abc123"}
        self._pr(2202, checks=checks)
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 1)

    def test_a_merged_pr_is_outside_the_ground(self):
        self._pr(2203, state="merged")
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 0)

    def test_a_checks_fact_off_the_head_judges_nothing(self):
        checks = _checks("another-head")
        self._pr(2204, checks=checks)
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 1)

    def test_an_unanswered_crank_is_retried_next_cycle(self):
        self._pr(2205)
        self.answer = (False, "the act could not be run")
        result = self._cycle()
        self.assertEqual(len(result.refused), 1)
        self.answer = (True, "watch land: landed")
        retried = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(retried.cranked), 1)

    def test_a_moved_head_is_a_new_ground(self):
        self._pr(2206)
        self._cycle()
        self.db.execute(
            "UPDATE pull_requests SET head = 'def456',"
            " checks = %s::jsonb WHERE number = 2206",
            (json.dumps(_checks("def456")),))
        self.db.commit()
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(result.cranked), 1)

    # -- the lag cure (the _18 specimens) --

    def test_a_lagging_row_is_cured_and_never_cranked(self):
        self._pr(2926, checks=_checks("abc123", settled_ago=3600))
        self.record = _record(
            2926, state="closed",
            merged_at="2026-12-28T09:30:00Z")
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
        self._pr(2927, checks=_checks("abc123", settled_ago=3600))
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
            2928, state="closed",
            merged_at="2026-12-28T09:59:30Z")
        result = self._cycle()
        self.assertEqual(self.reads, [])
        self.assertEqual(
            self.cranks, [("ViraXVespa/GameRight", 2928)])
        self.assertEqual(result.cured, [])
        self.assertEqual(self._state(2928), "open")

    def test_a_failed_live_read_leaves_the_row_to_the_crank(self):
        self._pr(2929, checks=_checks("abc123", settled_ago=3600))
        self.record = None
        result = self._cycle()
        self.assertEqual(
            self.cranks, [("ViraXVespa/GameRight", 2929)])
        self.assertEqual(result.cured, [])
        self.assertEqual(self._state(2929), "open")

    def test_a_deduped_lagging_row_is_still_cured(self):
        self._pr(2930, checks=_checks("abc123", settled_ago=3600))
        self.record = None
        first = self._cycle()
        self.assertEqual(len(first.cranked), 1)
        self.record = _record(
            2930, state="closed",
            merged_at="2026-12-28T09:30:00Z")
        second = self._cycle()
        self.assertEqual(second.deduped, 1)
        self.assertEqual(len(self.cranks), 1)
        self.assertEqual(len(second.cured), 1)
        self.assertEqual(self._state(2930), "merged")

    # -- the post-merge leg (the leg specimens) --

    _REPO = "ViraXVespa/DepthDriver"

    def _leg_config(self, checkout_root):
        return {"state": None, "sink": None,
                "checkout_root": checkout_root,
                "gameright": "gameright",
                "app_key": None, "app_id": None}

    def test_no_root_stands_down_by_name_once(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        result = LandingResult()
        config = self._leg_config(None)
        self.serve._assign_repo(
            result, self._REPO, config, assign=None, ground=None)
        self.serve._assign_repo(
            result, self._REPO, config, assign=None, ground=None)
        self.assertEqual(len(result.assignment_refused), 1)
        subject, ground = result.assignment_refused[0]
        self.assertEqual(subject, self._REPO)
        self.assertIn("no checkout root", ground)
        self.assertEqual(result.assigned, [])

    def test_an_assignment_is_recorded_and_the_tip_marked(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        calls = []

        def assign(repo, base_ref, tip):
            calls.append((repo, base_ref, tip))
            return {"form": "assigned",
                    "assigned": ["0.4.1-alpha.md"],
                    "commit": "assign-sha", "ground": ""}

        result = LandingResult()
        config = self._leg_config("/roots")
        ground = lambda repo: ("main", "tip-1")  # noqa: E731
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=ground)
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=ground)
        # The second cycle reads an unmoved tip: the
        # leg does not re-run the merge act over it.
        self.assertEqual(calls, [(self._REPO, "main", "tip-1")])
        self.assertEqual(len(result.assigned), 1)
        subject, text = result.assigned[0]
        self.assertEqual(subject, self._REPO)
        self.assertIn("0.4.1-alpha.md", text)
        self.assertIn("assign-sha", text)

    def test_a_refusal_is_unmarked_and_retried_on_movement(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        answers = iter([
            {"form": "refused", "assigned": [],
             "ground": "the merge act refused: a problem"},
            {"form": "none", "assigned": [], "ground": ""},
        ])
        result = LandingResult()
        config = self._leg_config("/roots")
        ground = lambda repo: ("main", "tip-1")  # noqa: E731
        assign = lambda repo, base, tip: next(answers)  # noqa: E731
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=ground)
        self.assertEqual(len(result.assignment_refused), 1)
        self.assertIn("a problem",
                      result.assignment_refused[0][1])
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=ground)
        self.assertEqual(len(result.assigned), 1)
        self.assertIn("no versionless entry",
                      result.assigned[0][1])

    def test_a_raising_assignment_is_recorded_not_raised(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        def assign(repo, base_ref, tip):
            raise RuntimeError("the checkout refused")

        result = LandingResult()
        config = self._leg_config("/roots")
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=lambda repo: ("main", "tip-1"))
        self.assertEqual(len(result.assignment_refused), 1)
        self.assertIn("could not be run",
                      result.assignment_refused[0][1])
        self.assertEqual(
            self.serve._landing_memory()["leg_ground"], {})

    def test_an_unreadable_ground_is_named_not_raised(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        def ground(repo):
            raise RuntimeError("the read refused")

        result = LandingResult()
        config = self._leg_config("/roots")
        self.serve._assign_repo(
            result, self._REPO, config,
            assign=lambda repo, base, tip: {"form": "none"},
            ground=ground)
        self.assertEqual(len(result.assignment_refused), 1)
        self.assertIn("could not be read",
                      result.assignment_refused[0][1])

    # -- the refusal record (GR #3104's specimens) --

    def _refusal_rows(self, kind=None):
        from gameright.signal import domainread

        self.db.rollback()
        rows = domainread.read_landing_refusals(self.db)
        if kind is not None:
            rows = [row for row in rows
                    if row["kind"] == kind]
        return rows

    def test_an_assignment_refusal_stands_as_a_row(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        result = LandingResult()
        config = self._leg_config("/roots")
        assign = lambda repo, base, tip: {  # noqa: E731
            "form": "refused", "assigned": [],
            "ground": "the assignment commit's push "
                      "refused: stale info"}
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=lambda repo: ("main", "tip-1"))
        self.assertEqual(len(result.assignment_refused), 1)
        rows = self._refusal_rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["kind"], "assignment")
        self.assertEqual(row["subject"], self._REPO)
        self.assertEqual(row["standing"], "tip-1")
        self.assertIn("push refused", row["ground"])

    def test_the_same_standing_refusing_again_writes_no_second_row(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        answers = iter([
            {"form": "refused", "assigned": [],
             "ground": "the push refused: first words"},
            {"form": "refused", "assigned": [],
             "ground": "the push refused: second words"},
        ])
        result = LandingResult()
        config = self._leg_config("/roots")
        ground = lambda repo: ("main", "tip-1")  # noqa: E731
        assign = lambda repo, base, tip: next(answers)  # noqa: E731
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=ground)
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=ground)
        self.assertEqual(len(result.assignment_refused), 2)
        rows = self._refusal_rows()
        self.assertEqual(len(rows), 1)
        # One row per standing, its ground current.
        self.assertEqual(
            rows[0]["ground"], "the push refused: second words")

    def test_a_crank_refusal_stands_as_a_row(self):
        self._pr(2211)
        self.answer = (False, "the act could not be run")
        result = self._cycle()
        self.assertEqual(len(result.refused), 1)
        rows = self._refusal_rows(kind="crank")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(
            row["subject"], "ViraXVespa/GameRight#2211")
        self.assertTrue(row["standing"])
        self.assertEqual(
            row["ground"], "the act could not be run")

    def test_a_performed_assignment_writes_no_row(self):
        from gameright.signal.domainconsume.results import (
            LandingResult)

        result = LandingResult()
        config = self._leg_config("/roots")
        assign = lambda repo, base, tip: {  # noqa: E731
            "form": "assigned",
            "assigned": ["0.4.1-alpha.md"],
            "commit": "assign-sha", "ground": ""}
        self.serve._assign_repo(
            result, self._REPO, config, assign=assign,
            ground=lambda repo: ("main", "tip-1"))
        self.assertEqual(len(result.assigned), 1)
        self.assertEqual(self._refusal_rows(), [])

    # -- the machinery identity (the wiring specimens) --

    def _capture_assign(self, config):
        from gameright.core.watchact import landingassign

        captured = {}

        def fake(repo, base_ref, tip, **kw):
            captured.update(kw)
            return {"form": "none", "assigned": [], "ground": ""}

        with mock.patch.object(
                landingassign, "default_assign", fake):
            self.serve._leg_assign(
                self._REPO, "main", "tip-1", config, assign=None)
        return captured

    def test_the_app_configuration_reaches_the_performance(self):
        with TemporaryDirectory() as estate:
            config = self._leg_config("/roots")
            config["app_key"] = str(
                Path(estate) / "landing-app.pem")
            config["app_id"] = "123456"
            captured = self._capture_assign(config)
            credential = captured["credential"]
            self.assertEqual(
                str(credential.key_path),
                str(Path(estate) / "landing-app.pem"))
            self.assertEqual(credential.app_id, "123456")

    def test_no_configuration_passes_no_credential(self):
        captured = self._capture_assign(self._leg_config("/roots"))
        self.assertIsNone(captured["credential"])

    def test_the_estate_directory_carries_the_configuration(self):
        # The configuration's estate form: the watch
        # state, the sink, the checkout root and the
        # identity pair read from the estate directory
        # the serve stands in, in their estate names.
        with TemporaryDirectory() as estate:
            root = Path(estate)
            (root / "landing-app.json").write_text(
                json.dumps({"app_id": "123456"}),
                encoding="utf-8")
            self.serve._estate_dir = root
            config = self.serve._landing_configuration()
            self.assertEqual(
                config["state"], str(root / "landing-watch.json"))
            self.assertEqual(
                config["sink"], str(root / "landing-events.jsonl"))
            self.assertEqual(
                config["checkout_root"],
                str(root / "landing-checkouts"))
            self.assertEqual(
                config["app_key"], str(root / "landing-app.pem"))
            self.assertEqual(config["app_id"], "123456")

    def test_the_configuration_carries_the_standing_program(self):
        # GR #3103: the leg's gameright is the
        # invoker's standing program — the serve's
        # own interpreter in module form — not an
        # executable spelled beside the interpreter
        # and never the bare name.
        import sys

        config = self.serve._landing_configuration()
        self.assertEqual(
            config["gameright"],
            [sys.executable, "-m", "gameright"])

    # -- the lifecycle: the ear and the stand-up
    #    re-read --

    def test_the_cycle_stands_under_the_serve_lifecycle(self):
        # A green ground standing before the serve
        # stands: the ear's stand-up cycle cranks it
        # with no notice fired and no cycle called by
        # hand — and the ear stands named on its own
        # connection while it waits.
        self._pr(2210, checks=_checks("abc123", settled_ago=60))
        stop = threading.Event()
        self.addCleanup(stop.set)
        cranked = []

        def fake_crank(repo, number, config):
            cranked.append((repo, number))
            return True, "watch land: landed"

        with mock.patch(
                "gameright.signal.publish.domain_serve_landing"
                "._crank_in_process", fake_crank):
            self.serve.start_landing_cycle(stop)
            deadline = time.time() + 15
            named = 0
            while time.time() < deadline:
                self.db.rollback()
                named = self.db.execute(
                    "SELECT count(*) FROM pg_stat_activity"
                    " WHERE application_name = 'serve-landing'"
                ).fetchone()[0]
                if named and cranked:
                    break
                time.sleep(0.1)
            self.assertEqual(named, 1)
            self.assertEqual(
                cranked, [("ViraXVespa/GameRight", 2210)])


if __name__ == "__main__":
    unittest.main()
