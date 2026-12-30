from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread, domainwrite  # noqa: E402
from gameright.signal.githubadapter import parse_ts  # noqa: E402


def _run(name, state, updated_at, conclusion=None):
    return {
        "name": name, "state": state, "conclusion": conclusion,
        "updated_at": updated_at, "head_sha": "abc123",
    }


class StalePendingTests(unittest.TestCase):
    """The staleness read (GR #2446), pure over the
    composed verdict's carried runs: the specimen's
    shape, and the shapes that must not fire."""

    def test_the_specimen_shape_names_the_stale_run(self):
        # DD #3053's landing, in the record's form: the
        # siblings settled; one run stands queued some
        # 25 minutes past its own start.
        runs = [
            _run("tests", "completed", "2026-12-22T10:00:00Z", "success"),
            _run("prove", "completed", "2026-12-22T10:01:00Z", "success"),
            _run("tests (2)", "queued", "2026-12-22T10:00:00Z"),
        ]
        now = parse_ts("2026-12-22T10:26:00Z")
        self.assertEqual(domainread.stale_pending(runs, now), ["tests (2)"])

    def test_a_young_wait_is_not_stale(self):
        runs = [
            _run("tests", "completed", "2026-12-22T10:00:00Z", "success"),
            _run("docs", "in_progress", "2026-12-22T10:21:00Z"),
        ]
        now = parse_ts("2026-12-22T10:26:00Z")
        self.assertEqual(domainread.stale_pending(runs, now), [])

    def test_the_bound_is_a_bound(self):
        runs = [
            _run("tests", "completed", "2026-12-22T10:00:00Z", "success"),
            _run("docs", "queued", "2026-12-22T10:16:00Z"),
        ]
        now = parse_ts("2026-12-22T10:26:00Z")
        self.assertEqual(domainread.stale_pending(runs, now), [])
        self.assertEqual(
            domainread.stale_pending(runs, now + 1.0), ["docs"])

    def test_no_settled_sibling_means_a_head_in_flight(self):
        runs = [
            _run("tests", "queued", "2026-12-22T10:00:00Z"),
            _run("docs", "in_progress", "2026-12-22T10:00:00Z"),
        ]
        now = parse_ts("2026-12-22T10:26:00Z")
        self.assertEqual(domainread.stale_pending(runs, now), [])

    def test_an_unstamped_fact_carries_no_age(self):
        runs = [
            _run("tests", "completed", "2026-12-22T10:00:00Z", "success"),
            _run("docs", "in_progress", ""),
        ]
        now = parse_ts("2026-12-22T10:26:00Z")
        self.assertEqual(domainread.stale_pending(runs, now), [])


class DomainReadPostgres_part11:
    def _land_stale_fact(self):
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"tests\": {\"state\": \"queued\", \"conclusion\": null,"
            " \"updated_at\": \"2026-12-22T10:00:00Z\","
            " \"head_sha\": \"abc123\"}}'::jsonb WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()

    def test_the_verdicts_own_runs_read_stale(self):
        self._land_stale_fact()
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["tests"])
        now = parse_ts("2026-12-22T10:26:00Z")
        self.assertEqual(
            domainread.stale_pending(verdict["checks"], now), ["tests"])
        young = parse_ts("2026-12-22T10:09:00Z")
        self.assertEqual(
            domainread.stale_pending(verdict["checks"], young), [])

    def test_a_derived_entry_cures_the_record(self):
        # The acceptance's first clause, in the layer's
        # form: the specimen head's stale check settles
        # from the derived entry alone — the fact stands
        # in the record with its ground, and the verdict
        # composes green over it.
        self._land_stale_fact()
        writer = domainwrite.DomainWriter(self.db)
        at = parse_ts("2026-12-22T10:26:00Z")
        landed = writer.land_derived_checks(
            "ViraXVespa/GameRight", 1771,
            [{"name": "tests", "status": "completed",
              "conclusion": "success", "suite": 55}],
            "abc123", at)
        self.assertEqual(landed, ["pull_request.checks.derived"])
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "green")
        self.assertEqual(verdict["status"], "PASS")
        # The derived entry stands in the record with
        # its ground, stamped at the re-read — under
        # its suite's slot (GR #2593: the record keys
        # a name's runs by suite, and the re-read
        # names the run's suite, so the lone standing
        # slot takes that key).
        fact = self.db.execute(
            "SELECT checks -> 'tests' FROM pull_requests"
            " WHERE id = %s", (self.pr,)).fetchone()[0]["55"]
        self.assertEqual(fact["derived"], "staleness re-read")
        self.assertEqual(fact["updated_at"], "2026-12-22T10:26:00Z")
        self.assertEqual(fact["state"], "completed")
        # And the cure fired once: the cured record
        # reads no staleness at the same instant.
        self.assertEqual(
            domainread.stale_pending(verdict["checks"], at), [])

    def test_a_derived_entry_for_a_running_check(self):
        # The acceptance's second clause: a check
        # genuinely still running past the bound
        # re-reads as running — the derived entry lands,
        # the verdict still waits, and the entry's own
        # stamp holds the bound so the cure does not
        # re-fire per reader.
        self._land_stale_fact()
        writer = domainwrite.DomainWriter(self.db)
        at = parse_ts("2026-12-22T10:26:00Z")
        landed = writer.land_derived_checks(
            "ViraXVespa/GameRight", 1771,
            [{"name": "tests", "status": "in_progress",
              "conclusion": None, "suite": 55}],
            "abc123", at)
        self.assertEqual(landed, ["pull_request.checks.derived"])
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["tests"])
        self.assertEqual(
            domainread.stale_pending(verdict["checks"], at), [])
        later = parse_ts("2026-12-22T10:37:00Z")
        self.assertEqual(
            domainread.stale_pending(verdict["checks"], later), ["tests"])

    def test_derived_facts_refuse_a_turned_over_head(self):
        self._land_stale_fact()
        writer = domainwrite.DomainWriter(self.db)
        at = parse_ts("2026-12-22T10:26:00Z")
        landed = writer.land_derived_checks(
            "ViraXVespa/GameRight", 1771,
            [{"name": "tests", "status": "completed",
              "conclusion": "success", "suite": 55}],
            "other999", at)
        self.assertEqual(landed, [])
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "unsettled")
        self.assertEqual(verdict["pending"], ["tests"])

    def test_a_derived_reason_lands_on_the_standing_fact(self):
        # GR #2864: the serve's cure lands the reason a
        # failing run stated in its own annotations on
        # the run's standing fact — the same fact, every
        # standing field preserved, with the reason and
        # its derived ground beside them — and the
        # verdict then composes the reason from the
        # record. A fact already carrying a reason, and
        # a name the record does not hold, each land
        # nothing: the reason is stated once, from its
        # own run.
        self.db.execute(
            "UPDATE pull_requests SET checks = checks ||"
            " '{\"Classify the change set\": {\"state\": \"completed\","
            " \"conclusion\": \"failure\","
            " \"updated_at\": \"2026-12-22T10:05:00Z\","
            " \"head_sha\": \"abc123\", \"run_id\": 777}}'::jsonb"
            " WHERE id = %s",
            (self.pr,),
        )
        self.db.commit()
        writer = domainwrite.DomainWriter(self.db)
        reason = ("Check the code map — UNMAPPED"
                  " packages/gameright-signal/src/gameright/signal/specimen.py")
        landed = writer.land_derived_check_reason(
            "ViraXVespa/GameRight", 1771,
            "Classify the change set", None, reason)
        self.assertEqual(landed, ["pull_request.checks.derived"])
        fact = self.db.execute(
            "SELECT checks -> 'Classify the change set'"
            " FROM pull_requests WHERE id = %s",
            (self.pr,)).fetchone()[0][""]
        self.assertEqual(fact["reason"], reason)
        self.assertEqual(fact["derived"], "fail-reason re-read")
        self.assertEqual(fact["state"], "completed")
        self.assertEqual(fact["conclusion"], "failure")
        self.assertEqual(fact["run_id"], 777)
        self.assertEqual(fact["head_sha"], "abc123")
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 1771)
        self.assertEqual(verdict["state"], "red")
        self.assertEqual(
            verdict["reasons"],
            [{"name": "Classify the change set",
              "conclusion": "failure", "reason": reason}])
        # The cure fires once: the fact now states its
        # reason, so a second landing lands nothing and
        # the stated reason stands unmoved.
        landed = writer.land_derived_check_reason(
            "ViraXVespa/GameRight", 1771,
            "Classify the change set", None, "another reason")
        self.assertEqual(landed, [])
        fact = self.db.execute(
            "SELECT checks -> 'Classify the change set'"
            " FROM pull_requests WHERE id = %s",
            (self.pr,)).fetchone()[0][""]
        self.assertEqual(fact["reason"], reason)
        # A name the record does not hold lands nothing.
        landed = writer.land_derived_check_reason(
            "ViraXVespa/GameRight", 1771,
            "No such run", None, reason)
        self.assertEqual(landed, [])
