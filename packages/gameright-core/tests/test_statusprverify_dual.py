from statusprverifykit import *  # noqa: F401,F403
import unittest
from statusprverifykit import T0, T1, checks, judge, pr, run


class DualEventTests(unittest.TestCase):
    """Issue #865: one head, two Actions runs under
    different events. The read carries no event
    field — a run's cluster is its check suite — so
    where two suites' standing runs for a name
    disagree, a settled failure dominates the green
    run set aside beside it."""

    def test_the_dual_event_pair_reads_red_and_names_both_runs(self):
        found = judge(
            checks(
                run("changelog", conclusion="skipped", started=T1,
                    id=202, check_suite={"id": 82}),
                run("changelog", conclusion="failure", started=T0,
                    id=201, check_suite={"id": 81}),
                run("tests", started=T0, id=203, check_suite={"id": 81}),
                run("tests", started=T1, id=204, check_suite={"id": 82}),
            ),
            pr(),
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "red")
        self.assertEqual(found.fields["failing"], ["changelog"])
        self.assertEqual(found.fields["contested"], ["changelog"])
        self.assertTrue(
            any("run 201" in line and "run 202" in line
                for line in found.lines)
        )
        self.assertTrue(
            any("changelog" in text and "201" in text
                for text in found.fields["judged_runs"])
        )

    def test_the_dd_2288_head_shape_reads_red_on_changelog_alone(self):
        # The recorded shape of DepthDriver PR #2288's
        # head 93212f274: the push-event suites stand
        # skipped where the pull_request suites ran,
        # and its changelog pair is skipped in suite
        # 134690282107 (started a second later) over a
        # failure in suite 134690334225.
        def real(name, suite, conclusion, started, run_id):
            return run(name, conclusion=conclusion, started=started,
                       id=run_id, check_suite={"id": suite},
                       head_sha="93212f274")

        found = judge(
            checks(
                real("changelog", 134690282107, "skipped",
                     "2026-12-16T15:12:03Z", 153533062427),
                real("changelog", 134690334225, "failure",
                     "2026-12-16T15:12:02Z", 153533013435),
                real("prove", 134690282107, "skipped",
                     "2026-12-16T15:11:55Z", 153533062001),
                real("prove", 134690334225, "success",
                     "2026-12-16T15:12:02Z", 153533013001),
                real("code-map", 134690282107, "skipped",
                     "2026-12-16T15:11:55Z", 153533062002),
                real("code-map", 134690334225, "success",
                     "2026-12-16T15:12:02Z", 153533013002),
            ),
            pr(head={"sha": "93212f274", "ref": "work/x"}),
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "red")
        self.assertEqual(found.fields["failing"], ["changelog"])
        self.assertEqual(found.fields["contested"], ["changelog"])

    def test_agreeing_suites_read_as_before(self):
        found = judge(
            checks(
                run("tests", started=T0, id=301, check_suite={"id": 81}),
                run("tests", started=T1, id=302, check_suite={"id": 82}),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "mergeable")
        self.assertEqual(found.fields["runs"], 1)
        self.assertEqual(found.fields["contested"], [])

    def test_a_rerun_inside_one_suite_still_supersedes(self):
        found = judge(
            checks(
                run("tests", conclusion="failure", started=T0,
                    id=401, check_suite={"id": 81}),
                run("tests", conclusion="success", started=T1,
                    id=402, check_suite={"id": 81}),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "mergeable")

    def test_a_same_second_disagreement_across_suites_is_red(self):
        found = judge(
            checks(
                run("tests", conclusion="failure", started=T0,
                    id=501, check_suite={"id": 81}),
                run("tests", conclusion="success", started=T0,
                    id=502, check_suite={"id": 82}),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "red")
        self.assertEqual(found.fields["contested"], ["tests"])

    def test_a_failure_beside_an_unsettled_suite_never_reads_green(self):
        found = judge(
            checks(
                run("tests", conclusion="failure", started=T0,
                    id=601, check_suite={"id": 81}),
                run("tests", status="in_progress", conclusion=None,
                    started=T1, id=602, check_suite={"id": 82}),
            ),
            pr(),
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unsettled")
        self.assertEqual(found.fields["failing"], ["tests"])
