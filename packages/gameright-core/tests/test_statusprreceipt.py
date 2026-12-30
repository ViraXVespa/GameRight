"""``gameright status landing-receipt`` (issue
#1041): the landing receipt assembled from live
reads. The composition is pure over the payloads,
so the fixtures are the recorded read shapes: a
merged PR whose receipt carries its merge commit
and its issue's closure, an open PR carrying its
live verdict and mergeability, a contested cluster
and a projection loss named in pr-verify's own
terms, an issue read that could not be taken
standing unsettled, and — at the handler, over a
patched gh seam — a set of PRs receipted in one
run and a PR whose own read fails refused in
plain words. No test touches live GitHub.
"""
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, statusprcompose, statusprreceipt
from gameright.core.cli import Context
from gameright.core.contract import Reporter
from gameright.core.registry import Registry

T0 = "2026-12-15T10:00:00Z"
T1 = "2026-12-15T10:05:00Z"
REPO = "ViraXVespa/GameRight"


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
        "title": "A landing",
        "html_url": f"https://github.com/{REPO}/pull/7",
        "body": "Refs #1041\n",
        "merged_at": None,
        "merge_commit_sha": None,
        "mergeable_state": "clean",
        "mergeable": True,
        "draft": False,
        "head": {"sha": "abc123", "ref": "work/x",
                 "repo": {"full_name": REPO}},
    }
    fact.update(overrides)
    return fact


def merged_pr(**overrides):
    base = {
        "state": "closed",
        "merged_at": "2026-12-15T11:00:00Z",
        "merge_commit_sha": "deadbeefcafe",
    }
    base.update(overrides)
    return pr(**base)


class ReferencedIssuesTests(unittest.TestCase):
    def test_both_linkage_forms_in_first_named_order(self):
        payload = pr(
            body="This does not close #663, whatever it says.\n"
                 "More prose.\nRefs #1041\nRefs #998, #999\n"
        )
        self.assertEqual(
            statusprcompose.referenced_issues(payload),
            [663, 1041, 998, 999],
        )

    def test_no_body_links_none(self):
        self.assertEqual(statusprcompose.referenced_issues(pr(body=None)), [])
        self.assertEqual(statusprcompose.referenced_issues({}), [])


class MergedReceiptTests(unittest.TestCase):
    def test_receipt_carries_merge_commit_and_issue_closure(self):
        found = statusprcompose.assemble(
            REPO, 7, merged_pr(), checks(run("tests"), run("prove")),
            None, {1041: {"state": "closed"}}, ("deleted", REPO),
        )
        text = "\n".join(found.lines)
        self.assertIn("merge commit deadbeefcafe", text)
        self.assertIn("Issues: #1041 closed.", text)
        self.assertIn("stands deleted", text)
        self.assertEqual(found.fields["verdict"], "landed")
        self.assertEqual(found.fields["merge_commit_sha"], "deadbeefcafe")
        self.assertEqual(found.fields["issues"], {1041: "closed"})
        self.assertEqual(found.fields["branch"], "deleted")
        self.assertEqual(found.fields["unsettled"], [])

    def test_merged_with_issue_open_names_the_hand_close(self):
        found = statusprcompose.assemble(
            REPO, 7, merged_pr(), checks(run("tests")),
            None, {1041: {"state": "open"}}, ("deleted", REPO),
        )
        text = "\n".join(found.lines)
        self.assertIn("#1041 open", text)
        self.assertIn("close by hand", text)
        self.assertEqual(found.fields["verdict"], "landed-issue-open")


class OpenReceiptTests(unittest.TestCase):
    def test_open_receipt_carries_live_verdict_and_mergeability(self):
        found = statusprcompose.assemble(
            REPO, 7, pr(), checks(run("tests"), run("prove")),
            None, {1041: {"state": "open"}}, ("standing", REPO),
        )
        self.assertEqual(found.fields["verdict"], "mergeable")
        self.assertEqual(found.fields["checks"], "green")
        self.assertEqual(found.fields["mergeability"], "mergeable")
        text = "\n".join(found.lines)
        self.assertIn("PR state: open", text)
        self.assertIn("MERGEABLE", text)
        self.assertIn("still stands", text)


class ContestedAndLostTests(unittest.TestCase):
    def test_contest_and_loss_named_in_pr_verify_terms(self):
        payload = checks(
            run("tests", conclusion="failure", check_suite={"id": 1}),
            run("tests", started=T1, check_suite={"id": 2}),
            run("prove"),
            run("foreign", head_sha="other999"),
        )
        found = statusprcompose.assemble(
            REPO, 7, pr(), payload, None,
            {1041: {"state": "open"}}, ("standing", REPO),
        )
        self.assertEqual(found.fields["contested"], ["tests"])
        self.assertEqual(found.fields["verdict"], "partial-read")
        self.assertEqual(len(found.fields["losses"]), 1)
        text = "\n".join(found.lines)
        self.assertIn("stands in more than one check suite", text)
        self.assertIn("head_sha other999", text)


class SupersessionTests(unittest.TestCase):
    """GR #2923's specimens: a completed run
    superseded by a successor — a run of the same
    name that started after its completion —
    no longer stands as the name's word, in any
    suite; concurrent runs displace nothing."""

    def assemble(self, payload):
        return statusprcompose.assemble(
            REPO, 7, pr(), payload, None,
            {1041: {"state": "open"}}, ("standing", REPO),
        )

    def test_a_successor_displaces_the_failure_it_succeeds(self):
        payload = checks(
            run("tests", conclusion="failure",
                started="2026-12-15T10:00:00Z",
                completed_at="2026-12-15T10:02:00Z",
                check_suite={"id": 1}),
            run("tests", conclusion="success",
                started="2026-12-15T11:00:00Z",
                completed_at="2026-12-15T11:02:00Z",
                check_suite={"id": 2}),
            run("prove"),
        )
        found = self.assemble(payload)
        self.assertEqual(found.fields["checks"], "green")
        self.assertEqual(found.fields["contested"], [])

    def test_a_concurrent_green_displaces_nothing(self):
        # Issue #865's case, stamps and all: the
        # green run started before the failure
        # completed — two events off one push, not
        # a succession — so the failure still
        # dominates and the contest still names it.
        payload = checks(
            run("tests", conclusion="failure",
                started="2026-12-15T10:00:00Z",
                completed_at="2026-12-15T10:10:00Z",
                check_suite={"id": 1}),
            run("tests", conclusion="success",
                started="2026-12-15T10:01:00Z",
                completed_at="2026-12-15T10:03:00Z",
                check_suite={"id": 2}),
            run("prove"),
        )
        found = self.assemble(payload)
        self.assertEqual(found.fields["contested"], ["tests"])
        self.assertNotEqual(found.fields["checks"], "green")

    def test_equal_stamps_displace_nothing(self):
        # The boundary: a green that started at the
        # failure's own completion instant shows no
        # succession — the cured record's shape
        # (GR #2593) normalizes a fact's stamps to
        # one instant, so equality is that shape's
        # ordinary standing, and issue #865's
        # dominance holds over it.
        payload = checks(
            run("tests", conclusion="failure",
                started="2026-12-15T10:00:00Z",
                completed_at="2026-12-15T10:02:00Z",
                check_suite={"id": 1}),
            run("tests", conclusion="success",
                started="2026-12-15T10:02:00Z",
                completed_at="2026-12-15T10:02:00Z",
                check_suite={"id": 2}),
            run("prove"),
        )
        found = self.assemble(payload)
        self.assertEqual(found.fields["contested"], ["tests"])
        self.assertNotEqual(found.fields["checks"], "green")

    def test_no_completion_stamp_no_displacement(self):
        # A failure carrying no completed_at cannot
        # be shown succeeded: a stamp the read does
        # not carry displaces nothing, and the
        # contest stands as it stood before the cure.
        payload = checks(
            run("tests", conclusion="failure",
                check_suite={"id": 1}),
            run("tests", started=T1, check_suite={"id": 2}),
            run("prove"),
        )
        found = self.assemble(payload)
        self.assertEqual(found.fields["contested"], ["tests"])


class UnsettledTests(unittest.TestCase):
    def test_failed_issue_read_stands_unsettled(self):
        found = statusprcompose.assemble(
            REPO, 7, merged_pr(), checks(run("tests")),
            None, {1041: None}, ("deleted", REPO),
        )
        self.assertEqual(found.fields["issues"], {1041: "unsettled"})
        text = "\n".join(found.lines)
        self.assertIn("#1041 unsettled", text)
        self.assertIn("Unsettled: the read of issue #1041", text)

    def test_failed_checks_read_stands_unsettled(self):
        found = statusprcompose.assemble(
            REPO, 7, pr(), None, None,
            {1041: {"state": "open"}}, ("standing", REPO),
        )
        self.assertTrue(
            any("check-runs read" in fact
                for fact in found.fields["unsettled"])
        )
        self.assertEqual(found.fields["checks"], "empty")


class HandlerTests(unittest.TestCase):
    def run_handler(self, pr_args, gh):
        args = SimpleNamespace(pr=pr_args, repo=REPO)
        registry = Registry()
        definitions.register(registry)
        out = Reporter(io.StringIO())
        ctx = Context(
            registry.get("status", "landing-receipt"), args, out, registry
        )
        with mock.patch.object(
            statusprreceipt, "_gh_json", side_effect=gh
        ), mock.patch.object(
            statusprreceipt, "_branch_state",
            return_value=("deleted", REPO),
        ):
            status, fields = statusprreceipt.landing_receipt(ctx)
        return status, fields, out.buffered

    @staticmethod
    def gh_for(payloads):
        def gh(*args):
            target = args[1]
            for marker, payload in payloads.items():
                if marker in target:
                    return payload
            return None
        return gh

    def test_a_set_assembles_one_receipt_per_pr(self):
        gh = self.gh_for({
            "pulls/7": merged_pr(),
            "pulls/8": pr(),
            "check-runs": checks(run("tests")),
            "issues/1041": {"state": "closed"},
        })
        status, fields, lines = self.run_handler(["7", "8"], gh)
        self.assertEqual(status, "PASS")
        self.assertEqual(len(fields["receipts"]), 2)
        heads = [l for l in lines if l.startswith("Landing receipt:")]
        self.assertEqual(len(heads), 2)

    def test_full_spec_names_its_own_repo(self):
        gh = self.gh_for({
            "pulls/7": merged_pr(),
            "check-runs": checks(run("tests")),
            "issues/1041": {"state": "closed"},
        })
        status, fields, _lines = self.run_handler(
            ["Other/Repo#7"], gh
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["receipts"][0]["repo"], "Other/Repo")

    def test_unreadable_pr_refuses_and_fails_the_run(self):
        status, fields, lines = self.run_handler(["9"], self.gh_for({}))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["refused"], ["9"])
        self.assertTrue(any("refused for PR #9" in l for l in lines))

    def test_no_pr_named_refuses(self):
        status, fields, _lines = self.run_handler([], self.gh_for({}))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-pr-named")


if __name__ == "__main__":
    unittest.main()
