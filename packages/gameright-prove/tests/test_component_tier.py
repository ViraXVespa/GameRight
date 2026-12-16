"""Component tier tests (issue #748): budgets over a subsystem's
total, banked through the size baselines.

file-cap and docs-size gain a component tier: a tree declares
components — a package or directory set — and the check totals
the bytes of each component's files. The total is banked in the
check's own baseline as a {"component", "bytes"} record and
judged by the standing / new / grown / stale split, under the
same never-up raise discipline as every entry: no declared
component limit, no tree cap — the banked total is the budget.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.core.found import file_components
from gameright.prove.baselinereport import baselines_report
from gameright.prove.baselines import (
    _write_cap_baseline,
    baseline_base_problems,
)
from gameright.prove.docssize import docs_size
from gameright.prove.filecap import file_cap
from gameright.prove.ruleset import prove_ruleset

CAP = "design/file-cap-baseline.json"
DOCS = "design/docs-baseline.json"

ROUTES = (
    "code_roots: [src]\n"
    "file_types:\n"
    "  python:\n"
    "    extensions: [.py]\n"
    "    limit: 100\n"
    "file_components:\n"
    "  whole:\n"
    "    paths: [src/*]\n"
    "  alpha:\n"
    "    paths: [src/a.py]\n"
    "  empty:\n"
    "    paths: [lib/*]\n"
)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def records(root: Path, rel: str) -> list[dict]:
    return json.loads((root / rel).read_text(encoding="utf-8"))


def component_records(root: Path, rel: str) -> dict[str, dict]:
    return {
        record["component"]: record
        for record in records(root, rel)
        if "component" in record
    }


class FileComponentsDeclarationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _components(self, routes_text: str | None):
        if routes_text is not None:
            write(self.root, "design/routes.yaml", routes_text)
        return file_components(self.root)

    def test_undeclared_declares_no_components(self):
        components, problem = self._components("code_roots: [src]\n")
        self.assertEqual(problem, "")
        self.assertEqual(components, [])

    def test_declared_components_parse(self):
        components, problem = self._components(ROUTES)
        self.assertEqual(problem, "")
        self.assertEqual(
            components,
            [
                ("whole", ("src/*",)),
                ("alpha", ("src/a.py",)),
                ("empty", ("lib/*",)),
            ],
        )

    def test_a_component_limit_is_refused(self):
        # The tier's doctrine: no declared limit — the banked
        # total is the budget, so a limit key is not a setting.
        components, problem = self._components(
            "file_components:\n  whole:\n    paths: [src/*]\n    limit: 500\n"
        )
        self.assertEqual(components, [])
        self.assertIn("only paths", problem)

    def test_empty_paths_is_a_problem(self):
        components, problem = self._components(
            "file_components:\n  whole:\n    paths: []\n"
        )
        self.assertEqual(components, [])
        self.assertIn("totals no files", problem)

    def test_duplicate_component_name_is_a_problem(self):
        components, problem = self._components(
            "file_components:\n"
            "  whole:\n    paths: [src/*]\n"
            "  whole:\n    paths: [lib/*]\n"
        )
        self.assertEqual(components, [])
        self.assertIn("more than once", problem)


class FileCapComponentTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", ROUTES)
        sized(self.root, "src/a.py", 60)
        sized(self.root, "src/b.py", 50)

    def _save(self, **kwargs):
        return file_cap(self.root, save_baseline=CAP, **kwargs)

    def test_totals_print_without_a_baseline(self):
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("COMPONENT\t110\twhole (2 file(s))", found.lines)
        # Overlap: a.py stands in both components and counts
        # toward each — components are independent totals.
        self.assertIn("COMPONENT\t60\talpha (1 file(s))", found.lines)
        self.assertIn("COMPONENT\t0\tempty (0 file(s))", found.lines)
        self.assertEqual(found.fields["components"], 3)

    def test_first_save_banks_totals_without_an_allowance(self):
        saved = self._save()
        self.assertEqual(saved.status, "PASS", saved.lines)
        banked = component_records(self.root, CAP)
        self.assertEqual(
            {name: record["bytes"] for name, record in banked.items()},
            {"whole": 110, "alpha": 60, "empty": 0},
        )
        judged = file_cap(self.root)
        self.assertEqual(judged.status, "PASS", judged.lines)
        self.assertEqual(judged.fields["components_baselined"], 3)
        self.assertEqual(judged.fields["components_unbaselined"], 0)

    def test_growth_under_every_file_cap_still_fails_the_total(self):
        self._save()
        sized(self.root, "src/a.py", 70)  # under the 100-byte cap
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["over"], 0)
        self.assertTrue(
            any(line.startswith("COMPONENT-GREW\t120\twhole") for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any(line.startswith("COMPONENT-GREW\t70\talpha") for line in found.lines),
            found.lines,
        )
        self.assertEqual(found.fields["components_unbaselined"], 2)

    def test_resave_of_growth_refuses_without_the_pair(self):
        self._save()
        sized(self.root, "src/a.py", 70)
        refused = self._save()
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["error"], "baseline-raise-refused")
        self.assertTrue(
            any("the component whole would rise 110 -> 120" in line for line in refused.lines),
            refused.lines,
        )
        # Nothing was written: the banked total still stands.
        self.assertEqual(component_records(self.root, CAP)["whole"]["bytes"], 110)

    def test_resave_of_growth_banks_under_the_pair_with_its_record(self):
        self._save()
        sized(self.root, "src/a.py", 70)
        saved = self._save(allow_raise=("the subsystem grew", "#748"))
        self.assertEqual(saved.status, "PASS", saved.lines)
        record = component_records(self.root, CAP)["whole"]
        self.assertEqual(record["bytes"], 120)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 110,
                    "to": 120,
                    "reason": "the subsystem grew",
                    "issue": "#748",
                }
            ],
        )
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_shrunk_total_is_stale_and_banks_on_a_plain_resave(self):
        self._save()
        sized(self.root, "src/b.py", 40)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(line.startswith("COMPONENT-STALE\twhole") for line in found.lines),
            found.lines,
        )
        self.assertEqual(found.fields["components_stale"], 1)
        saved = self._save()
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(component_records(self.root, CAP)["whole"]["bytes"], 100)
        self.assertEqual(file_cap(self.root).status, "PASS")

    def test_undeclared_component_stands_stale_until_banked(self):
        self._save()
        write(
            self.root,
            "design/routes.yaml",
            ROUTES.replace("  alpha:\n    paths: [src/a.py]\n", ""),
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                line.startswith("COMPONENT-STALE\talpha")
                and "no longer declared" in line
                for line in found.lines
            ),
            found.lines,
        )
        self._save()
        self.assertNotIn("alpha", component_records(self.root, CAP))

    def test_sliced_run_totals_nothing(self):
        self._save()
        sized(self.root, "src/a.py", 70)
        found = file_cap(self.root, type_name="python")
        self.assertFalse(
            any(line.startswith("COMPONENT") for line in found.lines),
            found.lines,
        )
        self.assertNotIn("components", found.fields)

    def test_broken_declaration_fails_the_check(self):
        write(
            self.root,
            "design/routes.yaml",
            ROUTES.replace(
                "  alpha:\n    paths: [src/a.py]\n",
                "  alpha:\n    paths: [src/a.py]\n    limit: 5\n",
            ),
        )
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "file-components-unreadable")

    def test_foreign_save_carries_component_records_forward(self):
        # A save that owns no components (the writers' None
        # form, as the Godot cap's saves run) never eats the
        # records it does not judge.
        self._save()
        refused = _write_cap_baseline(self.root, CAP, {}, {})
        self.assertEqual(refused, [])
        self.assertEqual(
            component_records(self.root, CAP)["whole"]["bytes"], 110
        )

    def test_component_record_form_survives_a_resave(self):
        # An entry the save does not change is written back as
        # its own span, byte for byte (issue #562's form
        # preservation covers the new record kind).
        write(
            self.root,
            CAP,
            '[{"component": "alpha", "bytes": 60}, '
            '{"component": "whole", "bytes": 110}]\n',
        )
        sized(self.root, "src/b.py", 55)  # whole grows; alpha stands
        saved = self._save(allow_raise=("growth", "#748"))
        self.assertEqual(saved.status, "PASS", saved.lines)
        text = (self.root / CAP).read_text(encoding="utf-8")
        self.assertIn('{"component": "alpha", "bytes": 60}', text)
        self.assertEqual(component_records(self.root, CAP)["whole"]["bytes"], 115)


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
        self.assertTrue(
            any(line.startswith("COMPONENT-GREW") for line in found.lines),
            found.lines,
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
        self.assertTrue(
            any(line.startswith("COMPONENT-STALE") for line in found.lines),
            found.lines,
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


class ComponentLandingTests(unittest.TestCase):
    """The landing derivation derives component records from
    the merged tree's measurements against the claims, under
    the same beyond-claim discipline as size entries."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Component Test")
        self._git("config", "user.email", "component@example.invalid")
        write(self.root, "design/routes.yaml", ROUTES)

    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def _commit_all(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)

    def test_beyond_claim_total_refuses_then_banks_under_the_pair(self):
        sized(self.root, "src/a.py", 60)
        sized(self.root, "src/b.py", 50)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: totals banked")
        self._git("checkout", "-b", "growth")
        sized(self.root, "src/a.py", 70)
        self._commit_all("growth: the subsystem grows")
        self._git("checkout", "main")
        write(self.root, "notes.txt", "an unrelated landing\n")
        self._commit_all("main: an unrelated change")
        self._git("checkout", "growth")
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        refused = baselines_report(self.root, save=True, landing_with="MERGE_HEAD")
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        banked = baselines_report(
            self.root,
            save=True,
            allowance=("the subsystem grew", "#748"),
            landing_with="MERGE_HEAD",
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(banked.fields["file_cap"], "banked")
        record = component_records(self.root, CAP)["whole"]
        self.assertEqual(record["bytes"], 120)
        self.assertEqual(
            record["raises"],
            [
                {
                    "from": 110,
                    "to": 120,
                    "reason": "the subsystem grew",
                    "issue": "#748",
                }
            ],
        )


class DocsSizeChangeBaseTests(unittest.TestCase):
    """Issue #873: docs-size's change judgement. The tiered
    judgement anchors on the baseline as it stands at the
    base ref; the working file is claims only, and stale
    banks at landing instead of failing the change."""

    TIERS = (("guide", 12_000, ("docs/*.md",)),)

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._git("init", "-q")
        self._git("config", "user.email", "test@example.com")
        self._git("config", "user.name", "Test")

    def _git(self, *args):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def _commit_all(self, message):
        self._git("add", "-A")
        self._git("commit", "-qm", message)

    def _write_baseline(self, records):
        write(self.root, DOCS, json.dumps(records, indent=2) + "\n")

    def _base_with_debt(self):
        sized(self.root, "docs/guide.md", 13_000)
        self._write_baseline([{"path": "docs/guide.md", "bytes": 13_000}])
        self._commit_all("standing debt, baselined")

    def test_growth_without_a_claim_fails(self):
        self._base_with_debt()
        sized(self.root, "docs/guide.md", 14_000)
        self._write_baseline([{"path": "docs/guide.md", "bytes": 14_000}])
        found = docs_size(self.root, tiers=self.TIERS, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)

    def test_growth_with_a_chained_claim_stands(self):
        self._base_with_debt()
        sized(self.root, "docs/guide.md", 14_000)
        self._write_baseline(
            [
                {
                    "path": "docs/guide.md",
                    "bytes": 14_000,
                    "raises": [
                        {
                            "from": 13_000,
                            "to": 14_000,
                            "reason": "recorded growth",
                            "issue": "#873",
                        }
                    ],
                }
            ]
        )
        found = docs_size(self.root, tiers=self.TIERS, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)

    def test_shrink_is_reported_and_never_taxed(self):
        self._base_with_debt()
        sized(self.root, "docs/guide.md", 9_000)
        found = docs_size(self.root, tiers=self.TIERS, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("banks at landing" in line for line in found.lines),
            found.lines,
        )

    def test_the_change_form_refuses_the_flat_sweep(self):
        self._base_with_debt()
        found = docs_size(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(
            found.fields.get("error"), "change-base-without-tiers"
        )


if __name__ == "__main__":
    unittest.main()
