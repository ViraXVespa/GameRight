from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import ActFixture, _git, _write
from test_watchact_rows import BenchmarkActFixture


WF_REL = ".github/workflows/gameright.yml"


class WorkflowsRegenActTests(ActFixture):
    """Issue #738: the workflows regeneration runs on every
    act, and a refusal flags like any other valid issue."""

    def test_every_act_regenerates_and_records_nothing_when_settled(self):
        calls = []

        def settled(checkout):
            calls.append(checkout)
            return False, None

        events, outcome = self.act(regenerate_workflows=settled)
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(len(calls), 1)
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertNotIn("workflows_regenerated", reconciled[0])
        self.assertNotIn("CI workflows regenerated", self.records[0])


class WorkflowsConflictActTests(BenchmarkActFixture):
    """Both landings regenerated the checks workflow their
    own way: the conflict is taken by neither side, and the
    landing regeneration's fresh pair is what lands."""

    def _feature_edit(self, seed):
        super()._feature_edit(seed)
        _write(seed, WF_REL, "name: feature workflows\n")

    def _main_edit(self, seed):
        super()._main_edit(seed)
        _write(seed, WF_REL, "name: main workflows\n")

    def _regen_fresh(self, checkout):
        _write(checkout, WF_REL, "name: fresh workflows\n")
        return True, None

    def act(self, **overrides):
        overrides.setdefault("regenerate_workflows", self._regen_fresh)
        return super().act(**overrides)

    def test_the_workflow_conflict_is_taken_by_neither_side(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        self.assertEqual(
            (self.work / WF_REL).read_text(encoding="utf-8"),
            "name: fresh workflows\n",
        )
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertTrue(reconciled[0]["workflows_regenerated"])
        self.assertIn("CI workflows regenerated at landing", self.records[0])
        self.assertIn("neither side was taken", self.records[0])
        remote = _git(self.work, "ls-remote", "origin", "feature").split()[0]
        self.assertEqual(remote, outcome["head"])


class DefaultWorkflowsSeamTests(unittest.TestCase):
    """The default seam (issue #738): a tree carrying no
    generated workflow regenerates nothing, trivially; a
    tree whose generator cannot settle the workflows
    refuses in plain words."""

    def test_a_tree_with_no_workflows_regenerates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            regenerated, refusal = watchact.default_regenerate_workflows(tmp)
        self.assertFalse(regenerated)
        self.assertIsNone(refusal)

    def test_an_unsettleable_workflow_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workflows = root / ".github" / "workflows"
            workflows.mkdir(parents=True)
            (workflows / "gameright.yml").write_text(
                "name: Fixture checks\n", encoding="utf-8"
            )
            # The generator stands on the tree's
            # declarations: an unreadable one refuses the
            # regeneration, and the seam names the refusal.
            design = root / "design"
            design.mkdir()
            (design / "routes.yaml").write_text(
                "just words, no entries\n", encoding="utf-8"
            )
            regenerated, refusal = watchact.default_regenerate_workflows(tmp)
        self.assertFalse(regenerated)
        self.assertIn(
            "the CI workflow regeneration at landing refused", refusal
        )
