import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.prove.baselinereport import baselines_report
from gameright.prove.baselines import (
    _write_cap_baseline,
    baseline_base_problems,
)
from gameright.prove.docssize import docs_size
from gameright.prove.filecap import file_cap
from gameright.prove.ruleset import prove_ruleset
from test_component_tier_FileComponentsDeclarationTests import CAP, DOCS, ROUTES, component_records, records, sized, write


class DocsSizeComponentTests(unittest.TestCase):
    TIERS = (("guide", 1000, ("docs/*",)),)
    COMPONENTS = (("guides", ("docs/*.md",)),)

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        sized(self.root, "docs/a.md", 300)
        sized(self.root, "docs/b.md", 300)

    def _judge(self, **kwargs):
        return docs_size(
            self.root,
            limit=1000,
            tiers=self.TIERS,
            components=self.COMPONENTS,
            **kwargs,
        )

    def test_totals_bank_and_judge(self):
        saved = self._judge(save_baseline=DOCS)
        self.assertEqual(saved.status, "PASS", saved.lines)
        banked = component_records(self.root, DOCS)
        self.assertEqual(banked["guides"]["bytes"], 600)
        judged = self._judge()
        self.assertEqual(judged.status, "PASS", judged.lines)
        self.assertEqual(judged.fields["components_baselined"], 1)

    def test_growth_under_every_tier_budget_fails_the_total(self):
        self._judge(save_baseline=DOCS)
        sized(self.root, "docs/a.md", 400)  # under its 1000 budget
        found = self._judge()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["over"], 0)
        self.assertTrue(
            any(line.startswith("COMPONENT-GREW\t700\tguides") for line in found.lines),
            found.lines,
        )
        refused = self._judge(save_baseline=DOCS)
        self.assertEqual(refused.status, "FAIL", refused.lines)
        saved = self._judge(
            save_baseline=DOCS, allow_raise=("the guides grew", "#748")
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(component_records(self.root, DOCS)["guides"]["bytes"], 700)

    def test_flat_sweep_totals_nothing(self):
        found = docs_size(self.root, components=self.COMPONENTS)
        self.assertNotIn("components", found.fields)
        self.assertFalse(
            any(line.startswith("COMPONENT") for line in found.lines),
            found.lines,
        )


class RulesetComponentTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _rules(self, text: str):
        write(self.root, "design/prove_rules.yaml", text)
        return prove_ruleset(self.root)

    def test_components_parse_beside_tiers(self):
        rules, problem = self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    limit: 1000\n"
            "    tiers:\n"
            "      guide:\n"
            "        limit: 1000\n"
            "        when: [\"docs/*\"]\n"
            "    components:\n"
            "      guides:\n"
            "        when: [\"docs/*.md\"]\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            rules["docs-size"]["components"], (("guides", ("docs/*.md",)),)
        )

    def test_file_cap_components_are_refused_here(self):
        rules, problem = self._rules(
            "checks:\n"
            "  file-cap:\n"
            "    components:\n"
            "      whole:\n"
            "        when: [\"src/*\"]\n"
        )
        self.assertIsNone(rules)
        self.assertIn("file_components", problem)

    def test_a_component_limit_is_refused(self):
        rules, problem = self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    components:\n"
            "      guides:\n"
            "        limit: 5000\n"
            "        when: [\"docs/*.md\"]\n"
        )
        self.assertIsNone(rules)
        self.assertIn("banked in the size baseline", problem)

    def test_a_component_without_paths_is_refused(self):
        rules, problem = self._rules(
            "checks:\n"
            "  docs-size:\n"
            "    components:\n"
            "      guides:\n"
            "        when: []\n"
        )
        self.assertIsNone(rules)
        self.assertIn("totals no docs", problem)


class ComponentReportTests(unittest.TestCase):
    """The re-save report classifies component movement in the
    shared vocabulary (issue #725's classification, extended):
    a grown total is a raise, a shrunk one is bankable, and the
    owning check's own movement rows are relayed."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", ROUTES)
        sized(self.root, "src/a.py", 60)
        sized(self.root, "src/b.py", 50)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)

    def test_grown_total_classifies_as_a_raise(self):
        sized(self.root, "src/a.py", 70)
        found = baselines_report(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["file_cap"], "raise")
        # The per-record movement lines stand behind --all
        # since the diff-form cure (issue #2721).
        whole = baselines_report(self.root, detail=True)
        self.assertTrue(
            any(line.startswith("COMPONENT-GREW") for line in whole.lines),
            whole.lines,
        )
        saved = baselines_report(
            self.root,
            save=True,
            allowance=("the subsystem grew", "#748"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(saved.fields["file_cap"], "banked")
        self.assertEqual(component_records(self.root, CAP)["whole"]["bytes"], 120)

    def test_shrunk_total_classifies_as_bankable(self):
        sized(self.root, "src/b.py", 40)
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "bankable")
        whole = baselines_report(self.root, detail=True)
        self.assertTrue(
            any(line.startswith("COMPONENT-STALE") for line in whole.lines),
            whole.lines,
        )


class ComponentBaseCheckTests(unittest.TestCase):
    """The base check judges size entries only (the pawl's
    stated limit, carried to the new kind as it was to dupes):
    a component record standing in the baseline is skipped,
    never a parse failure."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Component Test")
        self._git("config", "user.email", "component@example.invalid")
        write(self.root, "design/routes.yaml", ROUTES)
        sized(self.root, "src/a.py", 60)
        sized(self.root, "src/b.py", 50)

    def _git(self, *args):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_base_check_skips_component_records(self):
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._git("add", "-A")
        self._git("commit", "-m", "banked")
        self.assertEqual(baseline_base_problems(self.root, CAP, "HEAD"), [])
        judged = file_cap(self.root, baseline_base="HEAD")
        self.assertEqual(judged.status, "PASS", judged.lines)


class DocsSizeCoveredResaveTests(unittest.TestCase):
    """Issue #2026 on the docs-size writer: the coverage
    rule on the plain re-save. The tier budget is low
    enough that both guides stand recorded as size
    entries, so the standing claims carry per-file
    records for the component's members."""

    TIERS = (("guide", 250, ("docs/*",)),)
    COMPONENTS = (("guides", ("docs/*.md",)),)

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        sized(self.root, "docs/a.md", 400)
        sized(self.root, "docs/b.md", 300)

    def _judge(self, **kwargs):
        return docs_size(
            self.root,
            limit=1000,
            tiers=self.TIERS,
            components=self.COMPONENTS,
            **kwargs,
        )

    def _merge_up_standing_baseline(self):
        """a.md's growth stands in the per-file records
        under its own pair; the component record stands
        at the kept head's total (600) while the tree
        measures the composed 700."""
        write(
            self.root,
            DOCS,
            json.dumps(
                [
                    {
                        "path": "docs/a.md",
                        "bytes": 400,
                        "raises": [
                            {
                                "from": 300,
                                "to": 400,
                                "reason": "the guide grew",
                                "issue": "#111",
                            }
                        ],
                    },
                    {"path": "docs/b.md", "bytes": 300},
                    {"component": "guides", "bytes": 600},
                ]
            ),
        )

    def test_covered_growth_banks_without_the_pair(self):
        self._merge_up_standing_baseline()
        saved = self._judge(save_baseline=DOCS)
        self.assertEqual(saved.status, "PASS", saved.lines)
        record = component_records(self.root, DOCS)["guides"]
        self.assertEqual(record["bytes"], 700)
        self.assertNotIn("raises", record)
        self.assertEqual(self._judge().status, "PASS")

    def test_uncovered_growth_still_refuses(self):
        sized(self.root, "docs/a.md", 450)
        self._merge_up_standing_baseline()
        refused = self._judge(save_baseline=DOCS)
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertTrue(
            any(
                "the component guides would rise 600 -> 750" in line
                for line in refused.lines
            ),
            refused.lines,
        )
        self.assertEqual(
            component_records(self.root, DOCS)["guides"]["bytes"], 600
        )

