import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.prove.baselinereport import baselines_report
from gameright.prove.docssize import docs_size
from gameright.prove.filecap import file_cap
from test_component_tier_FileComponentsDeclarationTests import CAP, DOCS, ROUTES, component_records, records, sized, write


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


class FileCapChangeCoverageTests(unittest.TestCase):
    """Issue #2026 on the change judgement: an upward
    component claim the standing claims' per-file records
    cover judges without the pair; a rise composed in any
    part of unrecorded growth still refuses."""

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

    def _write_baseline(self, entries):
        write(self.root, CAP, json.dumps(entries, indent=2) + "\n")

    def _base(self):
        sized(self.root, "src/a.py", 150)
        sized(self.root, "src/b.py", 100)
        self._write_baseline(
            [
                {"path": "src/a.py", "bytes": 150},
                {"path": "src/b.py", "bytes": 100},
                {"component": "whole", "bytes": 250},
                {"component": "alpha", "bytes": 150},
                {"component": "empty", "bytes": 0},
            ]
        )
        self._commit_all("base: banked at 250")

    def test_covered_component_claim_judges_without_the_pair(self):
        # The members' growth stands in the claim's own
        # per-file records under their pairs; the component
        # claims carry no pair of their own, and the rise
        # is composed entirely of the recorded growth.
        self._base()
        sized(self.root, "src/a.py", 200)
        sized(self.root, "src/b.py", 160)
        self._write_baseline(
            [
                {
                    "path": "src/a.py",
                    "bytes": 200,
                    "raises": [
                        {
                            "from": 150,
                            "to": 200,
                            "reason": "alpha growth",
                            "issue": "#111",
                        }
                    ],
                },
                {
                    "path": "src/b.py",
                    "bytes": 160,
                    "raises": [
                        {
                            "from": 100,
                            "to": 160,
                            "reason": "beta growth",
                            "issue": "#222",
                        }
                    ],
                },
                {"component": "whole", "bytes": 360},
                {"component": "alpha", "bytes": 200},
                {"component": "empty", "bytes": 0},
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "PASS", found.lines)
        # The count field stands only when problems stand.
        self.assertEqual(found.fields.get("change_claim_problems", 0), 0)

    def test_uncovered_component_claim_still_fails(self):
        # An unrecorded member (c.py, under the file cap,
        # standing in no version's size records) grows
        # beyond the share it held in the base's total:
        # that part of the rise is covered by nothing, and
        # the component claim's missing pair is taxed
        # exactly as before.
        sized(self.root, "src/a.py", 150)
        sized(self.root, "src/b.py", 100)
        sized(self.root, "src/c.py", 40)
        self._write_baseline(
            [
                {"path": "src/a.py", "bytes": 150},
                {"path": "src/b.py", "bytes": 100},
                {"component": "whole", "bytes": 290},
                {"component": "alpha", "bytes": 150},
                {"component": "empty", "bytes": 0},
            ]
        )
        self._commit_all("base: banked at 290, c.py unrecorded")
        sized(self.root, "src/a.py", 200)
        sized(self.root, "src/b.py", 160)
        sized(self.root, "src/c.py", 90)
        self._write_baseline(
            [
                {
                    "path": "src/a.py",
                    "bytes": 200,
                    "raises": [
                        {
                            "from": 150,
                            "to": 200,
                            "reason": "alpha growth",
                            "issue": "#111",
                        }
                    ],
                },
                {
                    "path": "src/b.py",
                    "bytes": 160,
                    "raises": [
                        {
                            "from": 100,
                            "to": 160,
                            "reason": "beta growth",
                            "issue": "#222",
                        }
                    ],
                },
                {"component": "whole", "bytes": 450},
                {"component": "alpha", "bytes": 200},
                {"component": "empty", "bytes": 0},
            ]
        )
        found = file_cap(self.root, change_base="HEAD")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields.get("change_claim_problems"), 1)
        self.assertTrue(
            any("whole rose from 290" in line for line in found.lines),
            found.lines,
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
