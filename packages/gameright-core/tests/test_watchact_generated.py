from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
from watchactgeneratedkit import GeneratedActFixture, _catalog, _generated_runs  # noqa: F401
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import BASELINE, PR, REPO, _git, _write








class GeneratedActTests(GeneratedActFixture):
    def test_the_generated_stale_act_cures_a_clean_pr(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        new_head = outcome["head"]
        self.assertEqual(self._remote_head("feature"), new_head)
        # The regeneration ran on a clean merge — no
        # surface conflict stood to trigger it — and the
        # verify read judged the composed tree.
        self.assertEqual(len(self.regen_calls), 1)
        self.assertEqual(len(self.verify_calls), 1)
        catalog = _git(self.work, "show", f"{new_head}:generated/catalog.md")
        self.assertIn("composed", catalog)
        transitions = [e.get("transition") for e in events]
        self.assertIn("reconciled", transitions)
        reconciled = next(e for e in events if e.get("transition") == "reconciled")
        self.assertEqual(reconciled["trigger"], "generated-stale")
        self.assertEqual(reconciled["mergeable"], "clean")
        # The record names the transition and the landing.
        self.assertEqual(len(self.records), 1)
        text = self.records[0]
        self.assertIn("on the generated-stale transition", text)
        self.assertIn("the landing that caused it", text)
        self.assertIn(self.seed_sha, text)
        self.assertIn(self.main_sha, text)
        self.assertIn("read clean by the verify read", text)
        self.assertIn(new_head, watchverdict.reconciled_shas(self.state, REPO, PR))

    def test_a_tree_still_stale_after_regeneration_flags_and_pushes_nothing(self):
        def verify_stale(checkout):
            return False, ["catalog"], None

        events, outcome = self.act(verify=verify_stale)
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["reason"], "flagged")
        self.assertEqual(outcome["flag"], watchverdict.FLAG_GENERATED_STILL_STALE)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("catalog", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_a_verify_read_that_cannot_judge_flags_and_pushes_nothing(self):
        def verify_refused(checkout):
            return False, [], "the verify read over the composed tree refused: boom"

        events, outcome = self.act(verify=verify_refused)
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        self.assertEqual(self._remote_head("feature"), self.feature_sha)

    def test_without_the_transition_the_act_stands_down(self):
        state = watchverdict.new_state()
        entry = watchverdict.register(state, REPO, PR, "desk", "feature")
        watchverdict.apply_check_runs(state, REPO, PR, _generated_runs(self.feature_sha))
        events, outcome = watchact.reconcile_act(
            state, entry,
            pr_read=self.pr_read, checkout=self.work,
            rederive=self._rederive_ok, regenerate=self._regenerate_ok,
            verify=self._verify_ok, record=self._record,
        )
        self.assertFalse(outcome["acted"], outcome)
        self.assertEqual(outcome["reason"], "not-conflicting")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)


class GeneratedActConflictTests(GeneratedActFixture):
    conflict = True

    def test_the_generated_stale_act_serves_a_conflicting_pr(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(self._remote_head("feature"), outcome["head"])
        self.assertEqual(len(self.regen_calls), 1)
        self.assertEqual(len(self.verify_calls), 1)
        reconciled = next(e for e in events if e.get("transition") == "reconciled")
        self.assertEqual(reconciled["trigger"], "generated-stale")
        self.assertEqual(reconciled["mergeable"], "conflicting")
        self.assertIn("the conflict resolved by regeneration", self.records[0])
