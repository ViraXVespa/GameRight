"""The GitHub adapter's poll differ (githubadapter): baseline,
issue and PR derivations, comments, the adapter class."""
from githubadapterkit import *  # noqa: F401,F403
import unittest


class PollBaselineTest(unittest.TestCase):
    def test_first_poll_emits_nothing(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        board.add_pr(make_pr())
        events, state = ga.poll_once(CONFIG, board, ga.PollState(), observed_at=NOW)
        self.assertEqual(events, [])
        self.assertTrue(state.baselined)

    def test_state_round_trips_through_json(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        state = baselined(board)
        restored = ga.PollState.from_dict(json.loads(json.dumps(state.to_dict())))
        board.now = E("2026-12-17T06:00:00Z")
        board.close_issue(DD, 7)
        events, _ = poll(board, restored)
        self.assertEqual(types(events), ["issue.closed"])


class PollIssuesTest(unittest.TestCase):
    def board(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        return board

    def test_close_and_reopen(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.close_issue(DD, 7)
        events, state = poll(board, state)
        self.assertEqual(types(events), ["issue.closed"])
        board.now = E("2026-12-17T06:30:00Z")
        board.reopen_issue(DD, 7)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["issue.reopened"])

    def test_new_issue_after_baseline(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        state = baselined(board)
        board.add_issue(make_issue())
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["issue.opened"])

    def test_claim_label_diff(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.set_issue_labels(DD, 7, ("claimed",))
        events, state = poll(board, state)
        self.assertEqual(types(events), ["claim.taken"])
        board.now = E("2026-12-17T06:30:00Z")
        board.set_issue_labels(DD, 7, ())
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["claim.released"])

    def test_gate_label_diff_added_and_removed(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.set_issue_labels(DD, 7, ("blocked",))
        events, state = poll(board, state)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["change"], "added")
        board.now = E("2026-12-17T06:30:00Z")
        board.set_issue_labels(DD, 7, ())
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["gate.changed"])
        self.assertEqual(events[0].refs["change"], "removed")


class PollPullRequestsTest(unittest.TestCase):
    def board(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr())
        return board

    def test_merge_and_close(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T06:00:00Z")
        board.set_pr(DD, 11, state="closed", merged=True, merged_at=E("2026-12-17T06:00:00Z"))
        events, state = poll(board, state)
        self.assertEqual(types(events), ["pr.merged"])
        board = self.board()
        state = baselined(board)
        board.set_pr(DD, 11, state="closed")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.closed"])

    def test_head_change_is_an_update(self):
        board = self.board()
        state = baselined(board)
        board.set_pr(DD, 11, head_sha="fff9999aaa")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.updated"])

    def test_conflicted_with_zero_ci_names_the_conflict(self):
        board = self.board()
        state = baselined(board)
        board.set_pr(DD, 11, mergeable=False)  # checks stays "none": zero runs
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.conflicted"])
        self.assertEqual(events[0].refs["checks"], 0)
        self.assertEqual(events[0].refs["checks_state"], "none")
        self.assertIn("not a CI failure", events[0].summary)

    def test_conflicted_with_ci_carries_the_rollup_word(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(checks="success"))
        state = baselined(board)
        board.set_pr(DD, 11, mergeable=False)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.conflicted"])
        self.assertEqual(events[0].refs["checks_state"], "success")
        self.assertNotIn("0 CI runs", events[0].summary)

    def test_conflict_cleared_is_an_update(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(mergeable=False))
        state = baselined(board)
        board.set_pr(DD, 11, mergeable=True)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["pr.updated"])
        self.assertIn("conflict cleared", events[0].summary)

    def test_ci_transitions(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(checks="pending"))
        state = baselined(board)
        board.set_pr(DD, 11, checks="success")
        events, state = poll(board, state)
        self.assertEqual(types(events), ["ci.green"])
        board.set_pr(DD, 11, checks="failure")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["ci.red"])

    def test_pending_to_none_is_not_a_ci_event(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(checks="pending"))
        state = baselined(board)
        board.set_pr(DD, 11, checks="none")
        events, _ = poll(board, state)
        self.assertEqual(events, [])


class PollCommentsTest(unittest.TestCase):
    def board(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue(repo=GR, number=9))
        return board

    def test_principal_comment_fires_once(self):
        board = self.board()
        state = baselined(board)
        board.now = E("2026-12-17T05:10:00Z")
        board.add_comment(GR, 9, "ViraXVespa", "a ruling")
        events, state = poll(board, state)
        self.assertEqual(types(events), ["comment.created", "principal.commented"])
        events, _ = poll(board, state)
        self.assertEqual(events, [])

    def test_claim_and_release_comments_on_comment_board(self):
        board = self.board()
        state = baselined(board)
        board.add_comment(GR, 9, "SomeWorker", "/claim\nAgent: a seat")
        events, state = poll(board, state)
        self.assertEqual(types(events), ["comment.created", "claim.taken"])
        board.add_comment(GR, 9, "SomeWorker", "/release\nAgent: a seat")
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["comment.created", "claim.released"])

    def test_comment_on_pr(self):
        board = FixtureGitHub(now=E("2026-12-17T05:20:00Z"))
        board.add_pr(make_pr(repo=GR, number=9))
        state = baselined(board)
        board.add_comment(GR, 9, "SomeWorker", "a note", pr=True)
        events, _ = poll(board, state)
        self.assertEqual(types(events), ["comment.created"])
        self.assertEqual(events[0].refs["pr"], 9)


# ----------------------------------------------------------------
# Cross-path dedupe: the same movement, one key
# ----------------------------------------------------------------


class ChecksStateTest(unittest.TestCase):
    def test_states(self):
        self.assertEqual(gl.checks_state([]), ("none", 0))
        self.assertEqual(gl.checks_state([run("SUCCESS")]), ("success", 1))
        self.assertEqual(gl.checks_state([run("FAILURE")]), ("failure", 1))
        self.assertEqual(gl.checks_state([run(status="IN_PROGRESS")]), ("pending", 1))
        self.assertEqual(gl.checks_state([run("SUCCESS"), run("FAILURE")])[0], "failure")


class AdapterTest(unittest.TestCase):
    def test_sink_receives_webhook_events(self):
        sent = []
        adapter = ga.GitHubAdapter(CONFIG, sent.append)
        adapter.handle_webhook("issues", issue_payload("opened"))
        self.assertEqual(types(sent), ["issue.opened"])

    def test_poll_requires_a_source(self):
        adapter = ga.GitHubAdapter(CONFIG, lambda event: None)
        with self.assertRaises(RuntimeError):
            adapter.poll()

    def test_poll_drives_the_fixture_board_through_the_sink(self):
        board = FixtureGitHub(now=E("2026-12-17T05:00:00Z"))
        board.add_issue(make_issue())
        sent = []
        adapter = ga.GitHubAdapter(CONFIG, sent.append, source=board, clock=lambda: NOW)
        adapter.poll()  # the baseline: silent
        self.assertEqual(sent, [])
        board.now = E("2026-12-17T06:00:00Z")
        board.close_issue(DD, 7)
        adapter.poll()
        self.assertEqual(types(sent), ["issue.closed"])
        self.assertEqual(sent[0].ingress, "github-poll")




if __name__ == "__main__":
    unittest.main()
