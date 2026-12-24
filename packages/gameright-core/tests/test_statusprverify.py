"""``gameright status pr-verify`` (issue #729): the
verify-and-merge verdict derived mechanically from
the connector's saved reads. The judge is pure over
the payloads, so the fixtures are the recorded
payload shapes: settled green, red named, unsettled
(the glitch shape included), duplicate names in one
second, a superseded run, the empty read, the
conflicting PR, the draft, the combined-status
payload refused on its face, the envelope unwrapped
at the read seam, and the landing verdict over a
merged PR read. The projection-loss witnesses
(issue #898) stand in their own class: the dual-event
shape losing nothing, a foreign head's run named as
a loss, a misshapen record named and never
fabricated, and an unstamped run the cluster rule
cannot place. No test touches live GitHub.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, mcp, statusprverify
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

T0 = "2026-12-15T10:00:00Z"
T1 = "2026-12-15T10:05:00Z"


def run(name, status="completed", conclusion="success", started=T0, **extra):
    fact = {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started,
        "head_sha": "abc123",
    }
    fact.update(extra)
    return fact


def checks(*runs):
    return {"total_count": len(runs), "check_runs": list(runs)}


def pr(**overrides):
    fact = {
        "state": "open",
        "merged_at": None,
        "merge_commit_sha": None,
        "mergeable_state": "clean",
        "mergeable": True,
        "draft": False,
        "head": {"sha": "abc123", "ref": "work/x"},
    }
    fact.update(overrides)
    return fact


def judge(checks_payload, pr_payload=None, issue_payload=None):
    return statusprverify.judge(checks_payload, pr_payload, issue_payload)


class MergeVerdictTests(unittest.TestCase):
    def test_settled_green_and_clean_is_mergeable(self):
        found = judge(checks(run("tests"), run("prove")), pr())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "mergeable")
        self.assertTrue(any("MERGEABLE" in line for line in found.lines))

    def test_skipped_and_neutral_count_green(self):
        found = judge(
            checks(run("a", conclusion="skipped"), run("b", conclusion="neutral")),
            pr(),
        )
        self.assertEqual(found.fields["state"], "mergeable")

    def test_a_red_run_is_named_and_refuses(self):
        found = judge(checks(run("tests", conclusion="failure")), pr())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "red")
        self.assertEqual(found.fields["failing"], ["tests"])
        self.assertTrue(any("tests (failure)" in line for line in found.lines))

    def test_an_unsettled_run_is_a_wait_not_a_colour(self):
        found = judge(
            checks(run("tests"), run("prove", status="in_progress", conclusion=None)),
            pr(),
        )
        self.assertEqual(found.fields["state"], "unsettled")
        self.assertTrue(any("prove" in line for line in found.lines))

    def test_the_glitch_shape_is_unsettled_not_green(self):
        # A conclusion standing on an uncompleted status
        # (the PR #2026 shape) is not a settled verdict.
        found = judge(
            checks(run("tests", status="queued", conclusion="success")), pr()
        )
        self.assertEqual(found.fields["state"], "unsettled")

    def test_duplicate_names_in_one_second_are_each_read(self):
        found = judge(
            checks(
                run("prove", conclusion="success"),
                run("prove", conclusion="failure"),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "red")
        self.assertEqual(found.fields["runs"], 2)

    def test_a_superseded_run_does_not_carry_its_colour(self):
        found = judge(
            checks(
                run("tests", conclusion="failure", started=T0),
                run("tests", conclusion="success", started=T1),
            ),
            pr(),
        )
        self.assertEqual(found.fields["state"], "mergeable")
        self.assertEqual(found.fields["runs"], 1)

    def test_an_empty_read_is_not_a_state(self):
        found = judge(checks(), pr())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "empty-read")
        self.assertTrue(
            any("empty read is not a state" in line for line in found.lines)
        )

    def test_zero_runs_beside_a_conflict_is_the_conflicts_shape(self):
        found = judge(checks(), pr(mergeable_state="dirty", mergeable=False))
        self.assertEqual(found.fields["state"], "conflicting")

    def test_green_beside_a_conflict_is_not_mergeable(self):
        found = judge(
            checks(run("tests")), pr(mergeable_state="dirty", mergeable=False)
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "conflicting")
        self.assertEqual(found.fields["checks"], "green")

    def test_no_pr_read_certifies_nothing(self):
        found = judge(checks(run("tests")))
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unverified")

    def test_a_draft_is_named_not_passed(self):
        found = judge(checks(run("tests")), pr(draft=True))
        self.assertEqual(found.fields["state"], "draft")

    def test_a_closed_unmerged_pr_is_named(self):
        found = judge(checks(run("tests")), pr(state="closed"))
        self.assertEqual(found.fields["state"], "closed-unmerged")

    def test_the_combined_status_payload_is_refused_on_its_face(self):
        found = judge(
            {"state": "pending", "statuses": [], "total_count": 0}, pr()
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "refused")
        self.assertTrue(
            any("total_count 0" in line for line in found.lines)
        )

    def test_a_head_mismatch_between_reads_is_named(self):
        found = judge(
            checks(run("tests", head_sha="other999")),
            pr(),
        )
        self.assertTrue(
            any("different heads" in line for line in found.lines)
        )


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


class LandingVerdictTests(unittest.TestCase):
    def merged_pr(self):
        return pr(
            state="closed",
            merged_at="2026-12-15T11:00:00Z",
            merge_commit_sha="deadbeef",
        )

    def test_merged_with_the_issue_closed_lands(self):
        found = judge(checks(), self.merged_pr(), {"state": "closed"})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "landed")

    def test_merged_with_the_issue_open_fails_with_the_remedy(self):
        found = judge(checks(), self.merged_pr(), {"state": "open"})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "landed-issue-open")
        self.assertTrue(
            any("close it by hand" in line for line in found.lines)
        )

    def test_merged_without_an_issue_read_names_the_unread_half(self):
        found = judge(checks(), self.merged_pr())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any("issue half stands unread" in line for line in found.lines)
        )
        self.assertTrue(
            any("branch" in line and "gh" in line for line in found.lines)
        )


class HandlerTests(unittest.TestCase):
    def run_handler(self, **files):
        paths = {}
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        for key, payload in files.items():
            path = Path(tmp) / f"{key}.json"
            if payload is not None:
                path.write_text(
                    payload if isinstance(payload, str) else json.dumps(payload)
                )
            paths[key] = str(path) if payload is not None else ""
        args = SimpleNamespace(
            check_runs=paths.get("checks", ""),
            pr_read=paths.get("pr", ""),
            issue_read=paths.get("issue", ""),
        )
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-verify"), args, out, registry)
        status, fields = statusprverify.pr_verify(ctx)
        return status, fields, out.buffered

    def test_no_check_runs_read_refuses(self):
        status, fields, lines = self.run_handler()
        self.assertEqual((status, fields["error"]), ("FAIL", "no-check-runs-read"))
        self.assertTrue(any("--check-runs" in line for line in lines))

    def test_an_unreadable_file_refuses(self):
        status, fields, _ = self.run_handler(checks="{not json")
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-read"))

    def test_saved_reads_judge_through_the_handler(self):
        status, fields, _ = self.run_handler(
            checks=checks(run("tests")), pr=pr()
        )
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))

    def test_a_foreign_head_run_in_saved_reads_reads_partial(self):
        # Issue #898 through the handler: the saved
        # payload carries a run for another head, and
        # the verdict names the loss instead of judging
        # or dropping it.
        status, fields, lines = self.run_handler(
            checks=checks(
                run("tests"),
                run("prove", conclusion="failure", head_sha="other999"),
            ),
            pr=pr(),
        )
        self.assertEqual((status, fields["state"]), ("FAIL", "partial-read"))
        self.assertEqual(fields["lost_runs"], 1)
        self.assertTrue(any("different heads" in line for line in lines))

    def test_the_connector_envelope_unwraps_at_the_read_seam(self):
        envelope = {
            "result": {
                "content": [
                    {"type": "text", "text": json.dumps(checks(run("tests")))}
                ]
            }
        }
        status, fields, _ = self.run_handler(checks=envelope, pr=pr())
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))


class ServeFormTests(unittest.TestCase):
    """The serve form (issue #1698): with --serve the
    command asks the signal serve for the verdict the
    serve composed from the journal, prints it in the
    standing output form, and returns its standing —
    spending no GitHub API on the asking. The serve
    read is stubbed at the module's seam; no test
    touches a network."""

    ANSWER = {
        "repo": "ViraXVespa/GameRight",
        "pr": 11,
        "issue": None,
        "head_sha": "abc123",
        "status": "PASS",
        "state": "mergeable",
        "lines": ["PR verify: MERGEABLE — settled green, mergeable."],
        "table": ["PR verify: judged checks: name, status, conclusion",
                  "tests\tcompleted\tsuccess"],
        "fields": {"state": "mergeable", "checks": "green",
                   "mergeability": "mergeable", "source": "journal"},
        "served_at": 1_800_000_000.0,
    }

    def run_serve(self, read, **arg_overrides):
        args = SimpleNamespace(
            check_runs="", pr_read="", issue_read="",
            serve="https://serve.example", repo="ViraXVespa/GameRight",
            pr="11", issue="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-verify"), args, out, registry)
        original = statusprverify._serve_read
        statusprverify._serve_read = read
        try:
            status, fields = statusprverify.pr_verify(ctx)
        finally:
            statusprverify._serve_read = original
        return status, fields, out.buffered

    def test_the_serve_verdict_passes_through(self):
        asked = []

        def read(url):
            asked.append(url)
            return dict(self.ANSWER), None

        status, fields, lines = self.run_serve(read)
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["source"], "journal")
        self.assertIn("/pr-verdict?", asked[0])
        self.assertIn("repo=ViraXVespa%2FGameRight", asked[0])
        self.assertIn("pr=11", asked[0])
        # The judged table prints before the verdict lines,
        # the file form's own order.
        self.assertLess(
            lines.index("PR verify: judged checks: name, status, conclusion"),
            lines.index("PR verify: MERGEABLE — settled green, mergeable."))
        self.assertFalse(any("fail reason:" in line for line in lines))

    def _red_answer(self, **extra):
        answer = dict(self.ANSWER)
        answer.update(
            status="FAIL",
            state="red",
            lines=[
                "PR verify: NOT MERGEABLE — the settled runs stand "
                "red, named above."
            ],
            table=[
                "PR verify: judged checks: name, status, conclusion",
                "guards\tcompleted\tsuccess",
                "prove\tcompleted\ttimed_out",
                "tests\tcompleted\tfailure",
            ],
            fields={"state": "red", "checks": "red", "source": "journal"},
        )
        answer.update(extra)
        return answer

    def test_a_red_serve_answer_without_reasons_names_them_unavailable(self):
        asked = []

        def read(url):
            asked.append(url)
            return self._red_answer(), None

        status, fields, lines = self.run_serve(read)
        self.assertEqual(len(asked), 1)
        self.assertEqual((status, fields["state"]), ("FAIL", "red"))
        unavailable = (
            "reason unavailable; the source read carries none."
        )
        prove = (
            "PR verify: fail reason: prove (timed_out) — " + unavailable
        )
        tests = (
            "PR verify: fail reason: tests (failure) — " + unavailable
        )
        self.assertIn(prove, lines)
        self.assertIn(tests, lines)
        self.assertLess(lines.index("prove\tcompleted\ttimed_out"), lines.index(prove))
        self.assertLess(lines.index(prove), lines.index(tests))
        self.assertLess(
            lines.index(tests),
            lines.index(
                "PR verify: NOT MERGEABLE — the settled runs stand "
                "red, named above."
            ),
        )
        self.assertFalse(any("guards" in line and "fail reason:" in line for line in lines))

    def test_a_red_serve_answer_prints_the_reasons_it_carries(self):
        answer = self._red_answer(reasons=[
            {"name": "tests", "conclusion": "failure",
             "reason": "shard 0: AssertionError"},
        ])

        def read(url):
            return answer, None

        _status, _fields, lines = self.run_serve(read)
        self.assertIn(
            "PR verify: fail reason: tests (failure) — "
            "shard 0: AssertionError",
            lines,
        )
        self.assertIn(
            "PR verify: fail reason: prove (timed_out) — "
            "reason unavailable; the source read carries none.",
            lines,
        )
        self.assertEqual(sum("fail reason:" in line for line in lines), 2)

    def test_a_green_serve_answer_ignores_a_reasons_list(self):
        answer = dict(self.ANSWER)
        answer["reasons"] = [
            {"name": "tests", "conclusion": "failure",
             "reason": "should not print"},
        ]
        answer["table"] = [
            "PR verify: judged checks: name, status, conclusion",
            "tests\tcompleted\tfailure",
        ]

        _status, fields, lines = self.run_serve(lambda url: (answer, None))
        self.assertEqual(fields["state"], "mergeable")
        self.assertFalse(any("fail reason:" in line for line in lines))
        self.assertNotIn("should not print", "\n".join(lines))

    def test_an_unreachable_serve_refuses_without_a_verdict(self):
        status, fields, lines = self.run_serve(
            lambda url: (None, "the serve cannot be reached"))
        self.assertEqual((status, fields["error"]), ("FAIL", "serve-read"))
        self.assertTrue(any("No verdict was derived" in line for line in lines))

    def test_the_serve_form_names_its_pr_or_refuses(self):
        def forbidden(url):
            raise AssertionError("the serve was asked without a target")

        status, fields, _ = self.run_serve(forbidden, repo="")
        self.assertEqual((status, fields["error"]), ("FAIL", "no-serve-target"))
        status, fields, _ = self.run_serve(forbidden, pr="abc")
        self.assertEqual((status, fields["error"]), ("FAIL", "no-serve-target"))

    def test_a_bad_issue_number_refuses(self):
        status, fields, _ = self.run_serve(
            lambda url: (dict(self.ANSWER), None), issue="x")
        self.assertEqual((status, fields["error"]), ("FAIL", "bad-issue"))


class DerivedServeTests(unittest.TestCase):
    """The enrollment derivation (issue #1812): the
    surface's chain door read from its own standing
    state — a deployment in the discovery place
    declaring an endpoint, and its serve answering.
    Every seam is stubbed or stood in a temp
    directory; no test touches a network or the real
    home."""

    def deployment(self, config=None, raw=None):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        directory = Path(tmp)
        if raw is not None:
            (directory / "deployment.json").write_text(raw)
        elif config is not None:
            (directory / "deployment.json").write_text(json.dumps(config))
        return directory

    def derive(self, directory, answers):
        original_dir = statusprverify._deployment_dir
        original_answers = statusprverify._serve_answers
        statusprverify._deployment_dir = lambda: directory
        statusprverify._serve_answers = lambda url: answers
        try:
            return statusprverify.derived_serve()
        finally:
            statusprverify._deployment_dir = original_dir
            statusprverify._serve_answers = original_answers

    def test_the_env_names_the_deployment_directory(self):
        with mock.patch.dict(
            statusprverify.os.environ,
            {"GAMERIGHT_SIGNAL_DEPLOYMENT": "/somewhere/else"},
        ):
            self.assertEqual(
                statusprverify._deployment_dir(), Path("/somewhere/else")
            )

    def test_the_default_place_is_the_guided_forms(self):
        with mock.patch.dict(statusprverify.os.environ, {}, clear=True):
            self.assertEqual(
                statusprverify._deployment_dir(),
                Path.home() / "signal-deployment",
            )

    def test_the_endpoint_reads_host_and_port(self):
        directory = self.deployment({"host": "127.0.0.1", "port": 8790})
        self.assertEqual(
            statusprverify._deployment_endpoint(directory),
            "http://127.0.0.1:8790",
        )

    def test_the_endpoint_accepts_a_digit_string_port(self):
        directory = self.deployment({"host": "chain.local", "port": "8791"})
        self.assertEqual(
            statusprverify._deployment_endpoint(directory),
            "http://chain.local:8791",
        )

    def test_no_standing_deployment_names_no_endpoint(self):
        self.assertIsNone(statusprverify._deployment_endpoint(self.deployment()))
        self.assertIsNone(
            statusprverify._deployment_endpoint(self.deployment(raw="{no"))
        )
        self.assertIsNone(
            statusprverify._deployment_endpoint(
                self.deployment({"host": "127.0.0.1"})
            )
        )
        self.assertIsNone(
            statusprverify._deployment_endpoint(
                self.deployment({"port": 8790})
            )
        )

    def test_a_standing_deployment_whose_serve_answers_enrolls(self):
        directory = self.deployment({"host": "127.0.0.1", "port": 8790})
        self.assertEqual(self.derive(directory, True), "http://127.0.0.1:8790")

    def test_a_silent_serve_is_not_enrollment(self):
        directory = self.deployment({"host": "127.0.0.1", "port": 8790})
        self.assertIsNone(self.derive(directory, False))

    def test_no_deployment_is_not_enrollment(self):
        self.assertIsNone(self.derive(self.deployment(), True))

    def test_the_probe_reads_the_health_route(self):
        class Response:
            def __init__(self, body):
                self.body = body

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return self.body

        asked = []

        def fake_urlopen(url, timeout=None):
            asked.append(url)
            return Response(b'{"domain": {"tables_standing": 6}}')

        original = statusprverify.urllib.request.urlopen
        statusprverify.urllib.request.urlopen = fake_urlopen
        try:
            self.assertTrue(statusprverify._serve_answers("http://x:1"))
        finally:
            statusprverify.urllib.request.urlopen = original
        self.assertEqual(asked, ["http://x:1/health"])

    def test_the_probe_refuses_a_non_object_answer(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return b"[1, 2]"

        original = statusprverify.urllib.request.urlopen
        statusprverify.urllib.request.urlopen = (
            lambda url, timeout=None: Response()
        )
        try:
            self.assertFalse(statusprverify._serve_answers("http://x:1"))
        finally:
            statusprverify.urllib.request.urlopen = original


class EnrollmentSelectionTests(unittest.TestCase):
    """The derived form's door selection (issue
    #1812): with no door named, the surface's
    enrollment — stubbed at the derivation seam —
    chooses between the chain's composition and the
    file form's judgement of handed reads, fresh on
    every invocation; a door the caller names stands
    unmarked, exactly as before."""

    ANSWER = {
        "repo": "ViraXVespa/GameRight",
        "pr": 11,
        "issue": None,
        "head_sha": "abc123",
        "status": "PASS",
        "state": "mergeable",
        "lines": ["PR verify: MERGEABLE — settled green, mergeable."],
        "table": [],
        "fields": {"state": "mergeable", "checks": "green",
                   "mergeability": "mergeable", "source": "journal"},
        "served_at": 1_800_000_000.0,
    }

    def run_handler(self, derived, read=None, files=None, **arg_overrides):
        paths = {}
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        for key, payload in (files or {}).items():
            path = Path(tmp) / f"{key}.json"
            path.write_text(json.dumps(payload))
            paths[key] = str(path)
        args = SimpleNamespace(
            check_runs=paths.get("checks", ""),
            pr_read=paths.get("pr", ""),
            issue_read="",
            serve="",
            repo="ViraXVespa/GameRight",
            pr="11",
            issue="",
        )
        for key, value in arg_overrides.items():
            setattr(args, key, value)
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(registry.get("status", "pr-verify"), args, out, registry)
        originals = (
            statusprverify.derived_serve,
            statusprverify._serve_read,
        )
        statusprverify.derived_serve = lambda: derived
        if read is not None:
            statusprverify._serve_read = read
        try:
            status, fields = statusprverify.pr_verify(ctx)
        finally:
            statusprverify.derived_serve, statusprverify._serve_read = originals
        return status, fields, out.buffered

    def forbidden_read(self, url):
        raise AssertionError("the chain was asked on the file door")

    def test_an_enrolled_surface_reads_the_chain(self):
        asked = []

        def read(url):
            asked.append(url)
            return dict(self.ANSWER), None

        status, fields, _ = self.run_handler("http://127.0.0.1:9999", read)
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["enrollment"], "enrolled")
        self.assertTrue(asked[0].startswith("http://127.0.0.1:9999/pr-verdict?"))

    def test_the_derived_door_matches_the_named_door(self):
        read = lambda url: (dict(self.ANSWER), None)  # noqa: E731
        derived_run = self.run_handler("http://127.0.0.1:9999", read)
        named_run = self.run_handler(
            None, read, serve="http://127.0.0.1:9999"
        )
        self.assertEqual(derived_run[0], named_run[0])
        self.assertEqual(derived_run[2], named_run[2])
        derived_fields = dict(derived_run[1])
        derived_fields.pop("enrollment")
        self.assertEqual(derived_fields, named_run[1])
        self.assertNotIn("enrollment", named_run[1])

    def test_an_enrolled_surface_with_no_target_refuses_as_the_serve_form(self):
        status, fields, _ = self.run_handler(
            "http://127.0.0.1:9999", self.forbidden_read, repo="", pr=""
        )
        self.assertEqual(fields["error"], "no-serve-target")
        self.assertEqual(fields["enrollment"], "enrolled")

    def test_an_enrolled_surface_still_judges_handed_reads_without_a_target(self):
        status, fields, _ = self.run_handler(
            "http://127.0.0.1:9999",
            self.forbidden_read,
            files={"checks": checks(run("tests")), "pr": pr()},
            repo="",
            pr="",
        )
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["enrollment"], "enrolled")

    def test_an_unenrolled_surface_judges_handed_reads(self):
        status, fields, _ = self.run_handler(
            None,
            self.forbidden_read,
            files={"checks": checks(run("tests")), "pr": pr()},
        )
        self.assertEqual((status, fields["state"]), ("PASS", "mergeable"))
        self.assertEqual(fields["enrollment"], "not-enrolled")

    def test_an_unenrolled_surface_with_nothing_handed_refuses_as_the_file_form(self):
        status, fields, _ = self.run_handler(None, self.forbidden_read)
        self.assertEqual(fields["error"], "no-check-runs-read")
        self.assertEqual(fields["enrollment"], "not-enrolled")

    def test_the_door_is_rederived_at_every_read(self):
        read = lambda url: (dict(self.ANSWER), None)  # noqa: E731
        files = {"checks": checks(run("tests")), "pr": pr()}
        first = self.run_handler("http://127.0.0.1:9999", read, files=files)
        second = self.run_handler(None, self.forbidden_read, files=files)
        # The same ask, two surfaces' states: the chain
        # judged the first (its fields carry the
        # serve's own source), the handed reads the
        # second — the crossing changed the door with
        # no restart and no configuration act.
        self.assertEqual(first[1]["source"], "journal")
        self.assertEqual(first[1]["enrollment"], "enrolled")
        self.assertNotIn("source", second[1])
        self.assertEqual(second[1]["enrollment"], "not-enrolled")
        self.assertEqual(second[1]["state"], "mergeable")


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "pr-verify")
        self.assertEqual(mcp.ACCESS["status pr-verify"], "read")


if __name__ == "__main__":
    unittest.main()
