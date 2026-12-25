from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import io
import json
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, watch, watchact, watchverdict
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from watchactkit import ActFixture, BASELINE, PR, REPO, _git, _runs, _write


class FlagTests(ActFixture):
    def test_a_content_conflict_flags_and_pushes_nothing(self):
        seed = self.tmp / "seed"
        _git(seed, "checkout", "feature")
        _write(seed, "src.txt", "ONE-feature\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "feature edits the line")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        _write(seed, "src.txt", "ONE-main\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "main edits the line")
        _git(seed, "push", "origin", "main")
        # Re-fire the green at the new head and re-read the PR.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.pr_read = dict(self.pr_read)
        self.pr_read["head"] = {"ref": "feature", "sha": self.feature_sha}
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("src.txt", flags[0]["issue"])
        # The clearing-act remedy rides the beyond-growth
        # record only (issue #701); other flag classes
        # carry none.
        self.assertNotIn("remedy", flags[0])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(watchverdict.reconcile_failure_count(self.state, REPO, PR), 1)
        self.assertEqual(self.records, [])

    def test_a_baseline_refusal_flags_beyond_growth(self):
        refusal = (
            "the docs-size baseline re-derivation at landing refused: "
            "RESULT FAIL docs-size grew beyond the measured growth"
        )

        def rederive_refusing(checkout):
            return [], [], refusal

        events, outcome = self.act(rederive=rederive_refusing)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_BASELINE_BEYOND_GROWTH)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["issue"], refusal)
        # Issue #701: the flag record names its clearing
        # act — the page trimmed or split to within the
        # union of the claims, a raise under the standing
        # override the named exception.
        self.assertIn("trimmed or split", flags[0]["remedy"])
        self.assertIn("union of the claims", flags[0]["remedy"])
        self.assertIn("the named exception", flags[0]["remedy"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_repeated_failure_stops_the_act(self):
        watchverdict.note_reconcile_failure(self.state, REPO, PR, "content-conflict")
        watchverdict.note_reconcile_failure(self.state, REPO, PR, "content-conflict")
        events, outcome = self.act()
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_REPEATED_FAILURE)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("failed 2 times", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])

    def test_no_trigger_no_act(self):
        state = watchverdict.new_state()
        entry = watchverdict.register(state, REPO, PR, "desk", "feature")
        events, outcome = watchact.reconcile_act(
            state, entry, pr_read=self.pr_read, checkout=self.work,
            rederive=self._rederive_ok, record=self._record,
        )
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-triggered")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)

    def test_a_clean_pr_read_stands_down(self):
        read = dict(self.pr_read)
        read["mergeable"] = True
        read["mergeable_state"] = "clean"
        events, outcome = self.act(pr_read=read)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "not-conflicting")
        self.assertEqual(events, [])


class ReconcileActCliTests(ActFixture):
    def test_the_command_reconciles_and_writes_the_sink(self):
        state_path = self.tmp / "watch.json"
        watch.save_state(state_path, self.state)
        read_path = self.tmp / "pr-read.json"
        read_path.write_text(json.dumps(self.pr_read), encoding="utf-8")
        sink = self.tmp / "sink.jsonl"
        registry = Registry()
        definitions.register(registry)
        command = registry.get("watch", "reconcile-act")
        out = Reporter(io.StringIO())
        ctx = Context(
            command,
            SimpleNamespace(
                repo=REPO, pr=PR, checkout=str(self.work),
                pr_read=str(read_path), state=str(state_path), sink=str(sink),
            ),
            out, registry,
        )
        with mock.patch.object(watchact.defaults, "default_rederive", self._rederive_ok), \
                mock.patch.object(watchact.ledger, "default_record", self._record):
            result, fields = watchact.reconcile_act_command(ctx)
        self.assertEqual(result, "PASS")
        self.assertTrue(fields["acted"])
        self.assertEqual(fields["head"], self._remote_head("feature"))
        # The act's default re-derivation is #661's landing
        # derivation, judged against the incoming side it
        # merged in — the base ref rides the seam.
        self.assertEqual(self.rederive_refs, ["origin/main"])
        lines = [json.loads(line) for line in sink.read_text(encoding="utf-8").splitlines()]
        self.assertIn("reconciled", [row.get("transition") for row in lines])
        self.assertIn("reconciled:", "\n".join(out.buffered))
