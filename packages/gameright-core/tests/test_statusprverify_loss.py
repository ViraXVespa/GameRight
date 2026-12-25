from statusprverifykit import *  # noqa: F401,F403
import unittest
from statusprverifykit import T0, T1, checks, judge, pr, run


class ProjectionLossTests(unittest.TestCase):
    """Issue #898: the projection from the raw payload
    is explicit, and every run in it is accounted for
    — judged, set aside in a named contest, superseded
    by its cluster's standing run, or named as a loss
    with the reason it could not be attributed. A
    verdict computed over losses does not certify."""

    def test_the_dual_event_shape_loses_nothing(self):
        # Both event sets judged, none dropped: the
        # payload's four runs stand in the judged set
        # or the contest, and the loss list is empty.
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
        self.assertEqual(found.fields["losses"], [])
        self.assertEqual(found.fields["lost_runs"], 0)
        self.assertEqual(found.fields["contested"], ["changelog"])

    def test_a_superseded_run_is_no_loss(self):
        # The dedupe rule represents a superseded run
        # by its cluster's standing run — accounted,
        # not lost.
        found = judge(
            checks(
                run("tests", conclusion="failure", started=T0),
                run("tests", conclusion="success", started=T1),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "mergeable")
        self.assertEqual(found.fields["losses"], [])

    def test_a_foreign_head_run_is_named_not_judged_not_silent(self):
        # A failing run carrying another head is not
        # this head's evidence: it does not redden the
        # judged half, and it does not vanish — it is
        # named as a loss, and the verdict over the
        # partial read does not certify.
        found = judge(
            checks(
                run("tests"),
                run("prove", conclusion="failure", head_sha="other999",
                    id=777),
            ),
            pr(),
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "partial-read")
        self.assertEqual(found.fields["checks"], "green")
        self.assertEqual(found.fields["failing"], [])
        self.assertEqual(found.fields["lost_runs"], 1)
        self.assertTrue(
            any("prove" in text and "777" in text
                for text in found.fields["losses"])
        )
        self.assertTrue(
            any("different heads" in line and "other999" in line
                for line in found.lines)
        )

    def test_a_wholly_foreign_read_is_partial_not_empty(self):
        # Runs stand in the payload, so the read is not
        # empty — but none is attributable to this head.
        found = judge(checks(run("tests", head_sha="other999")), pr())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "partial-read")
        self.assertEqual(found.fields["checks"], "partial")
        self.assertTrue(
            any("none could be attributed" in line for line in found.lines)
        )

    def test_a_non_object_record_is_a_named_loss(self):
        found = judge(checks(run("tests"), "not-a-run-record"), pr())
        self.assertEqual(found.fields["state"], "partial-read")
        self.assertEqual(found.fields["lost_runs"], 1)
        self.assertTrue(
            any("not a check-run object" in line for line in found.lines)
        )

    def test_a_nameless_record_is_a_named_loss(self):
        found = judge(
            checks(run("tests"), run("", id=555)), pr()
        )
        self.assertEqual(found.fields["state"], "partial-read")
        self.assertEqual(found.fields["lost_runs"], 1)
        self.assertTrue(
            any("carries no name" in line for line in found.lines)
        )

    def test_an_unstamped_run_the_cluster_cannot_place_is_a_loss(self):
        # Beside a stamped run of its name, a run with
        # no readable started_at cannot be placed in
        # the cluster order — named, not vanished.
        found = judge(
            checks(
                run("tests", conclusion="success", started=T0, id=601),
                run("tests", conclusion="failure", started=None, id=602),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "partial-read")
        self.assertEqual(found.fields["lost_runs"], 1)
        self.assertTrue(
            any("no readable started_at" in line for line in found.lines)
        )

    def test_an_unstamped_run_alone_is_judged_as_a_wait(self):
        # Standing alone in its name, the unstamped run
        # is the cluster's standing run — judged (as
        # unsettled), not lost.
        found = judge(
            checks(
                run("tests", status="queued", conclusion=None,
                    started=None),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "unsettled")
        self.assertEqual(found.fields["losses"], [])
