"""The roadmap reads' output forms (GR #2719): the summary
by default, the scoped read per group, the whole read behind
--all — under the output principle (a command's default
output is its verdict; detail is the exception, carried on
failure or produced when a flag asks for it). The specimens
plant a small roadmap and a drift universe, and read the
summary whole inside the served-output contract's budget
with no store round-trip."""
from roadmapkit import *  # noqa: F401,F403
from gameright.core.contract.result import (
    DEFAULT_MAX_BYTES,
    DEFAULT_MAX_LINES,
)
from roadmapkit import TreeCase, clean_gh, gh_issue
from test_roadmap_board import ISSUES_SOURCE


def _body(found) -> str:
    return "\n".join(found.lines)


class ListFormTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def test_summary_reads_whole_inside_the_budget(self):
        found = self.roadmap("list")
        self.assertEqual(found.status, "PASS")
        self.assertLessEqual(len(found.lines), DEFAULT_MAX_LINES)
        self.assertLessEqual(len(_body(found)), DEFAULT_MAX_BYTES)
        text = _body(found)
        self.assertIn("by state:", text)
        self.assertIn("M1 — Core: 1 of 2 done", text)
        self.assertIn("Holding pen: 1 open, 0 done", text)
        # No item line stands in the summary.
        self.assertFalse(
            any("claimed-piece —" in ln for ln in found.lines),
            found.lines,
        )

    def test_whole_form_carries_the_items_the_summary_counts(self):
        summary = self.roadmap("list")
        whole = self.roadmap("list", all=True)
        self.assertEqual(whole.status, "PASS")
        # The group lines stand identical in both forms.
        for ln in summary.lines:
            if " — " in ln and "done (" in ln:
                self.assertIn(ln, whole.lines)
        text = _body(whole)
        self.assertIn("open: claimed-piece — Claimed piece", text)
        self.assertIn("open: pen-piece — Pen piece", text)
        self.assertEqual(summary.fields, whole.fields)


class IssuesFormTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def drift_gh(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray")
        )
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        return gh

    def test_summary_counts_sum_to_the_whole_forms_drift(self):
        gh = self.drift_gh()
        summary = self.run_issues(gh)
        whole = self.run_issues(gh, all=True)
        self.assertEqual(summary.status, "FAIL")
        self.assertEqual(whole.status, "FAIL")
        self.assertEqual(summary.fields["drift"], 2)
        self.assertEqual(
            summary.fields["drift"], whole.fields["drift"]
        )
        # The summary serves no drift line, and reads whole
        # inside the budget.
        self.assertFalse(
            any(ln.startswith("- ") for ln in summary.lines),
            summary.lines,
        )
        self.assertLessEqual(len(summary.lines), DEFAULT_MAX_LINES)
        self.assertLessEqual(
            len(_body(summary)), DEFAULT_MAX_BYTES
        )
        text = _body(summary)
        self.assertIn("unclaimed milestone labels: 1", text)
        self.assertIn("state drift: 1", text)
        self.assertIn("milestone M1: 2", text)
        # The whole form serves both lines, in the standing
        # order (labels before states).
        whole_text = _body(whole)
        self.assertIn(
            "issue #99 (Stray) carries milestone:M1", whole_text
        )
        self.assertIn(
            "issue #11 is closed, so item claimed-piece derives "
            "done",
            whole_text,
        )
        self.assertLess(
            whole_text.index("issue #99"),
            whole_text.index("issue #11 is closed"),
        )

    def test_scoped_read_serves_one_groups_drift(self):
        gh = self.drift_gh()
        scoped = self.run_issues(gh, milestone="M1")
        self.assertEqual(scoped.status, "FAIL")
        self.assertEqual(scoped.fields["drift"], 2)
        text = _body(scoped)
        self.assertIn("in milestone M1:", text)
        self.assertIn("issue #99 (Stray)", text)
        self.assertIn("the whole read stands at 2 drift item(s)", text)

    def test_scoped_read_with_no_drift_in_scope_passes(self):
        gh = self.drift_gh()
        scoped = self.run_issues(gh, milestone="M2")
        self.assertEqual(scoped.status, "PASS")
        self.assertEqual(scoped.fields["drift"], 0)
        self.assertIn(
            "roadmap issues ok in milestone M2", _body(scoped)
        )

    def test_scope_naming_no_declared_group_fails_and_names_itself(self):
        gh = self.drift_gh()
        found = self.run_issues(gh, milestone="M9")
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "no milestone M9 stands in this roadmap",
            _body(found),
        )
