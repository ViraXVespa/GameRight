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


class RoutineActTests(ActFixture):
    def test_the_routine_case_reconciles_without_a_flag(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        new_head = outcome["head"]
        self.assertNotEqual(new_head, self.feature_sha)
        self.assertEqual(self._remote_head("feature"), new_head)
        transitions = [e.get("transition") for e in events]
        self.assertIn("green-unmergeable", transitions)
        self.assertIn("reconciled", transitions)
        self.assertNotIn(watchverdict.FLAG_TRANSITION, transitions)
        # The merged tree: the sibling's entry stands, the branch's
        # entry carries the corrected label, the baseline is the
        # re-derived one.
        names = sorted(p.name for p in (self.work / "changelog" / "unreleased").glob("*.md"))
        self.assertEqual(names, ["0.1.1-sibling.md", "0.1.2-feature.md"])
        self.assertEqual(
            (self.work / "design" / "docs-baseline.json").read_text(encoding="utf-8"),
            BASELINE % 20,
        )
        # The act stands on the PR's record, with its evidence.
        self.assertEqual(len(self.records), 1)
        text = self.records[0]
        self.assertIn("merged origin/main", text)
        self.assertIn(
            "changelog/unreleased/0.1.1-feature.md → changelog/unreleased/0.1.2-feature.md",
            text,
        )
        self.assertIn("baselines re-derived at landing", text)
        self.assertIn(new_head, text)
        # And the reconciled head is remembered for the red judgement.
        self.assertIn(new_head, watchverdict.reconciled_shas(self.state, REPO, PR))

    def test_red_on_the_reconciled_head_flags_the_valid_issue(self):
        _, outcome = self.act()
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, _runs(outcome["head"], "failure")
        )
        self.assertEqual([e["verdict"] for e in fired if e["verdict"]], ["red"])
        flags = [e for e in fired if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["flag"], watchverdict.FLAG_RED_ON_RECONCILED)
        self.assertIn("checks red on the reconciled tree", flags[0]["issue"])

    def test_red_on_an_ordinary_head_flags_nothing(self):
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR, _runs(self.feature_sha, "failure")
        )
        self.assertEqual([e["verdict"] for e in fired], ["red"])
        self.assertFalse(any(e.get("transition") == watchverdict.FLAG_TRANSITION for e in fired))


class RegistryRegenActTests(ActFixture):
    """Issue #732: a conflict in the registry surfaces is not a
    content conflict — the act regenerates the surfaces from the
    merged tree and reconciles. A regeneration refusal flags
    the conflict it could not resolve."""

    def _registry_conflict(self):
        seed = self.tmp / "seed"
        _git(seed, "checkout", "feature")
        _write(seed, "generated/catalog.md", "feature's catalog\n")
        _write(seed, "generated/mcp_tools.json", "feature's tools\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "feature regenerates")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        _write(seed, "generated/catalog.md", "main's catalog\n")
        _write(seed, "generated/mcp_tools.json", "main's tools\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "main regenerates")
        _git(seed, "push", "origin", "main")
        # Re-fire the green at the new head and re-read the PR.
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.pr_read = dict(self.pr_read)
        self.pr_read["head"] = {"ref": "feature", "sha": self.feature_sha}

    def test_a_registry_conflict_reconciles_by_regeneration(self):
        self._registry_conflict()
        calls = []

        def regenerate(checkout):
            calls.append(checkout)
            _write(checkout, "generated/catalog.md", "regenerated catalog\n")
            # The act stages every registry surface, the job index
            # included, so the file has to stand even though the
            # event records the list this callback returns.
            _write(checkout, "generated/jobs.md", "regenerated jobs\n")
            _write(checkout, "generated/mcp_tools.json", "regenerated tools\n")
            return ["generated/catalog.md", "generated/mcp_tools.json"], None

        events, outcome = self.act(regenerate=regenerate)
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(calls, [self.work])
        self.assertEqual(self._remote_head("feature"), outcome["head"])
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(
            reconciled[0]["regenerated"],
            ["generated/catalog.md", "generated/mcp_tools.json"],
        )
        self.assertIn("registry surfaces regenerated at landing", self.records[0])
        self.assertEqual(
            (self.work / "generated" / "catalog.md").read_text(encoding="utf-8"),
            "regenerated catalog\n",
        )

    def test_a_regeneration_refusal_flags_the_content_conflict(self):
        self._registry_conflict()
        refusal = (
            "the registry regeneration at landing refused: "
            "the tree does not carry the registry's source"
        )

        def regenerate_refusing(checkout):
            return None, refusal

        events, outcome = self.act(regenerate=regenerate_refusing)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        flags = [e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION]
        self.assertEqual(len(flags), 1)
        self.assertIn("refused", flags[0]["issue"])
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(self.records, [])
