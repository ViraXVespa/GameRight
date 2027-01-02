from statusprsubmitkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core.statusprsubmit.scaffold import scaffold_text
from statusprsubmitkit import (
    COMPLETED_ENTRY,
    GhStub,
    PR_URL,
    change_commit,
    commit,
    entry_commit,
    git,
    make_tree,
    remote_branches,
    run_submit,
    write,
)


class SubmitTests(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.tree, self.remote = make_tree(Path(tmp) / "specimen")

    def test_a_known_change_set_submits_whole(self):
        # The derived diff judges the change set the branch
        # carries: a committed change with its completed entry
        # committed beside it checks green as a step of the
        # act, the branch pushes, and the PR opens — its
        # reference the result.
        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        status, fields, _lines, gh = run_submit(self.tree)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "submitted")
        self.assertEqual(fields["pr"], PR_URL)
        self.assertEqual(fields["entry"], "next-pr-submit-3035.md")
        self.assertEqual(fields["version"], "0.4.0")
        self.assertEqual(fields["base"], "main")
        creates = [c for c in gh.calls if c[:2] == ("pr", "create")]
        self.assertEqual(len(creates), 1)
        self.assertIn("seat/3035-pr-submit", creates[0])
        self.assertIn("main", creates[0])
        self.assertIn("specimen/repo", creates[0])
        self.assertIn("seat/3035-pr-submit", remote_branches(self.remote))

    def test_an_entry_less_change_is_scaffolded_and_refused(self):
        change_commit(self.tree)
        status, fields, lines, gh = run_submit(self.tree)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "entry-scaffolded")
        scaffold = (
            self.tree / "changelog" / "unreleased" / "next-pr-submit-3035.md"
        )
        self.assertTrue(scaffold.is_file())
        text = scaffold.read_text(encoding="utf-8")
        self.assertIn("bump: <major|minor|patch>", text)
        self.assertIn("kind: <added|changed|deprecated|removed|fixed|security>", text)
        self.assertTrue(any("scaffolded" in line for line in lines))
        self.assertEqual(gh.calls, [])
        self.assertNotIn("seat/3035-pr-submit", remote_branches(self.remote))

    def test_an_uncompleted_entry_standing_in_the_tree_refuses(self):
        change_commit(self.tree)
        write(
            self.tree,
            "changelog/unreleased/next-pr-submit-3035.md",
            scaffold_text(3035),
        )
        status, fields, lines, gh = run_submit(self.tree)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "entry-incomplete")
        named = " ".join(lines)
        for site in ("bump", "ship", "kind", "summary"):
            self.assertIn(site, named)
        self.assertEqual(gh.calls, [])
        self.assertNotIn("seat/3035-pr-submit", remote_branches(self.remote))

    def test_a_committed_uncompleted_entry_refuses_without_a_second(self):
        # The scaffold's own failure shape, committed by hand:
        # the gather cannot stand it in the pool, and the act
        # names it uncompleted instead of scaffolding another.
        change_commit(self.tree)
        entry_commit(
            self.tree, "next-pr-submit-3035.md", scaffold_text(3035)
        )
        status, fields, _lines, gh = run_submit(self.tree)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "entry-incomplete")
        entries = sorted(
            p.name
            for p in (self.tree / "changelog" / "unreleased").iterdir()
            if p.name != "README.md"
        )
        self.assertEqual(entries, ["next-pr-submit-3035.md"])
        self.assertEqual(gh.calls, [])

    def test_a_red_check_stops_the_submission(self):
        # Two completed entries in one change set: the family's
        # check goes red (exactly one entry per change), and
        # the red is the submission's own failure — no push,
        # no PR.
        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        entry_commit(self.tree, "next-second-change-3035.md")
        status, fields, lines, gh = run_submit(self.tree)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "check-failed")
        self.assertGreaterEqual(fields["problems"], 1)
        self.assertTrue(any("stopped" in line for line in lines))
        self.assertEqual(gh.calls, [])
        self.assertNotIn("seat/3035-pr-submit", remote_branches(self.remote))

    def test_a_completed_entry_standing_in_the_tree_is_committed(self):
        change_commit(self.tree)
        write(
            self.tree,
            "changelog/unreleased/next-pr-submit-3035.md",
            COMPLETED_ENTRY,
        )
        status, fields, _lines, gh = run_submit(self.tree)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "submitted")
        head = git(self.tree, "log", "--format=%s", "-1").strip()
        self.assertEqual(
            head,
            "changelog: the next-pr-submit-3035.md entry "
            "(gameright status pr-submit)",
        )
        self.assertEqual(git(self.tree, "status", "--porcelain"), "")
        self.assertIn("seat/3035-pr-submit", remote_branches(self.remote))
        creates = [c for c in gh.calls if c[:2] == ("pr", "create")]
        self.assertEqual(len(creates), 1)
        # The composed body: the entry's summary, then the
        # closing line for the branch's issue.
        body = creates[0][creates[0].index("--body") + 1]
        self.assertIn("The specimen change stands", body)
        self.assertIn("Closes #3035", body)
        # The title defaulted to the issue's own title.
        title = creates[0][creates[0].index("--title") + 1]
        self.assertEqual(title, "The specimen issue's own title")

    def test_auto_merge_arms_on_the_opened_pr(self):
        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        status, fields, _lines, gh = run_submit(self.tree, auto_merge=True)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["auto_merge"], "armed")
        merges = [c for c in gh.calls if c[:2] == ("pr", "merge")]
        self.assertEqual(len(merges), 1)
        self.assertIn("--auto", merges[0])
        self.assertIn("7", merges[0])

    def test_a_submission_registers_the_workers_interest(self):
        # The amendment's specimen (GR #3021): a submission
        # with a worker named registers the interest as its
        # final step, and the registration names the
        # submitting worker and the opened PR — in the
        # condition's name, its watch, and its summary.
        from statusprsubmitkit import ARM_CALLS

        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        status, fields, lines, gh = run_submit(
            self.tree, worker="gr-3035-pr-submit", desk="GameRight"
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "submitted")
        self.assertEqual(fields["pr"], PR_URL)
        self.assertEqual(fields["registration"], "armed")
        self.assertEqual(
            fields["registration_name"],
            "pr-settling-gr-3035-pr-submit-repo-7",
        )
        self.assertEqual(len(ARM_CALLS), 1)
        arming = ARM_CALLS[0]
        self.assertEqual(arming.name, fields["registration_name"])
        self.assertEqual(arming.panel, "pull_requests")
        self.assertEqual(arming.repo, "specimen/repo")
        self.assertEqual(arming.number, 7)
        self.assertEqual(arming.desk, "GameRight")
        self.assertEqual(arming.kind, "pr.settled")
        self.assertIn("gr-3035-pr-submit", arming.summary)
        self.assertIn("specimen/repo#7", arming.summary)
        self.assertTrue(any("registered" in line for line in lines))

    def test_the_registration_watches_the_verdicts_settling(self):
        # GR #3021's build: the watch stands re-pointed
        # from the row's merged standing to the verdict's
        # settling — the panel's `verdict_settled` field
        # and the boolean standing itself, composed
        # in-process — and the delivery states the
        # settling, not the merged completion it replaces.
        from statusprsubmitkit import ARM_CALLS

        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        status, fields, lines, gh = run_submit(
            self.tree, worker="gr-3035-pr-submit", desk="GameRight"
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["registration"], "armed")
        self.assertEqual(len(ARM_CALLS), 1)
        arming = ARM_CALLS[0]
        self.assertEqual(arming.field, "verdict_settled")
        self.assertIs(arming.equals, True)
        self.assertIn("has settled", arming.summary)
        self.assertNotIn("stands merged", arming.summary)
        named = " ".join(lines)
        self.assertIn("verdict stands settled", named)

    def test_a_resubmission_takes_the_standing_pr(self):
        # GR #3076's landing act: a submission for a branch
        # whose PR already stands takes that PR as its
        # reference — the push is its update — and registers
        # the worker's interest against the standing PR's
        # number. No create call stands.
        from statusprsubmitkit import ARM_CALLS, GhStub

        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        gh = GhStub()
        gh.standing_pr = {"number": 7, "url": PR_URL}
        status, fields, lines, gh = run_submit(
            self.tree, gh=gh,
            worker="gr-3035-pr-submit", desk="GameRight",
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "submitted")
        self.assertEqual(fields["pr"], PR_URL)
        self.assertEqual(fields["registration"], "armed")
        creates = [c for c in gh.calls if c[:2] == ("pr", "create")]
        self.assertEqual(creates, [])
        self.assertEqual(len(ARM_CALLS), 1)
        self.assertEqual(ARM_CALLS[0].number, 7)
        self.assertTrue(any("already stands" in line for line in lines))
        self.assertIn("seat/3035-pr-submit", remote_branches(self.remote))

    def test_a_failed_registration_states_the_submission_incomplete(self):
        # The failure face: the PR stands opened, and the
        # submission states its own incompleteness in plain
        # words — the interest is not registered and the
        # worker will not be woken.
        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        status, fields, lines, gh = run_submit(
            self.tree,
            worker="gr-3035-pr-submit",
            desk="GameRight",
            arm_status="FAIL",
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "registration-failed")
        self.assertEqual(fields["pr"], PR_URL)
        self.assertEqual(fields["registration"], "failed")
        named = " ".join(lines)
        self.assertIn("stands incomplete", named)
        self.assertIn("could not be registered", named)
        self.assertIn("will not be woken", named)
        creates = [c for c in gh.calls if c[:2] == ("pr", "create")]
        self.assertEqual(len(creates), 1)
        self.assertIn("seat/3035-pr-submit", remote_branches(self.remote))

    def test_no_worker_registers_nothing(self):
        from statusprsubmitkit import ARM_CALLS

        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        status, fields, _lines, _gh = run_submit(self.tree)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["registration"], "none")
        self.assertEqual(ARM_CALLS, [])

    def test_a_repo_no_remote_names_refuses(self):
        # The specimen's origin is a local path: with no
        # --repo named, the derivation reads no OWNER/REPO
        # from it and the act refuses, naming --repo.
        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        status, fields, _lines, gh = run_submit(self.tree, repo="")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-repo")
        self.assertEqual(gh.calls, [])
        self.assertNotIn("seat/3035-pr-submit", remote_branches(self.remote))

    def test_uncommitted_changes_outside_the_entry_refuse(self):
        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        write(self.tree, "src.txt", "uncommitted work\n")
        status, fields, lines, gh = run_submit(self.tree)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "tree-not-clean")
        self.assertTrue(any("src.txt" in line for line in lines))
        self.assertEqual(gh.calls, [])


class LabelledGhStub(GhStub):
    """The gh seam with the card's labels standing:
    the labels read answers the specimen's label set,
    the title read its title, as the two reads' own
    --json faces name them."""

    def __init__(self, labels=()):
        super().__init__()
        self.labels = list(labels)

    def gh_json(self, *args):
        if args[:2] == ("issue", "view") and "labels" in args:
            return {"labels": [
                {"name": name} for name in self.labels]}
        return super().gh_json(*args)


class FieldStepTests(unittest.TestCase):
    """The submission's field step (GR #3188): the
    card's fields set from the priority (and severity)
    the card itself states, the standing reported
    beside the arms; what cannot be set named, never
    dressed as set."""

    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.tree, self.remote = make_tree(Path(tmp) / "specimen")
        self.sets: list[tuple] = []

    def _setter(self, repo, issue, field, value):
        self.sets.append((repo, issue, field, value))
        return value

    def _submit(self, gh, setter=None, standings=None):
        from gameright.core.statusprsubmit import submit as sm

        standings = standings or {}

        def standing(repo, issue, field):
            return standings.get(field, "")

        change_commit(self.tree)
        entry_commit(self.tree, "next-pr-submit-3035.md")
        with mock.patch.object(
                sm, "_set_issue_field",
                setter or self._setter), \
                mock.patch.object(
                    sm, "_field_standing", standing):
            return run_submit(self.tree, gh=gh)

    def test_the_cards_stated_priority_and_severity_are_set(self):
        gh = LabelledGhStub(
            labels=["priority:high", "severity:major",
                    "task:signal"])
        status, fields, lines, _ = self._submit(gh)
        self.assertEqual(status, "PASS")
        self.assertEqual(
            self.sets,
            [("specimen/repo", 3035, "Priority", "high"),
             ("specimen/repo", 3035, "Severity", "major")])
        self.assertEqual(fields["priority_field"], "high")
        self.assertEqual(fields["severity_field"], "major")
        named = " ".join(lines)
        self.assertIn("Priority field: card #3035's field "
                      "stands at high", named)

    def test_a_field_the_card_already_states_governs(self):
        # A card filed in the fields' era carries no
        # priority label; its standing field is the
        # statement the step reads (the field governs,
        # GR #3185), and the set confirms it standing.
        gh = LabelledGhStub(labels=["task:signal"])
        status, fields, _lines, _ = self._submit(
            gh, standings={"Priority": "critical"})
        self.assertEqual(status, "PASS")
        self.assertEqual(
            self.sets,
            [("specimen/repo", 3035, "Priority", "critical")])
        self.assertEqual(fields["priority_field"], "critical")

    def test_a_card_stating_no_priority_names_its_empty_slot(self):
        gh = LabelledGhStub(labels=["task:signal"])
        status, fields, lines, _ = self._submit(gh)
        self.assertEqual(status, "PASS")
        self.assertEqual(self.sets, [])
        self.assertEqual(fields["priority_field"],
                         "unset — the card states no priority")
        self.assertNotIn("severity_field", fields)
        self.assertIn("states no priority", " ".join(lines))

    def test_a_refused_set_is_named_not_dressed(self):
        def refusing(repo, issue, field, value):
            raise RuntimeError("the platform refused the set")

        gh = LabelledGhStub(labels=["priority:critical"])
        status, fields, lines, _ = self._submit(gh, setter=refusing)
        self.assertEqual(status, "PASS")
        self.assertTrue(
            fields["priority_field"].startswith("not-set — "))
        self.assertIn("the platform refused the set",
                      fields["priority_field"])
        self.assertIn("Priority field: not set", " ".join(lines))


if __name__ == "__main__":
    unittest.main()
