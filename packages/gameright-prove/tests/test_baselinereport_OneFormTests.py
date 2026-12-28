import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.godot.prove import script_cap
from gameright.prove.baselinereport import baselines_report
from gameright.prove.docssize import docs_size
from gameright.prove.filecap import file_cap
from test_baselinereport_FileCapFlowTests import (
    CAP,
    DOCS,
    PY_ROUTES,
    SCRIPT,
    TreeTests,
    sized,
    write,
)


GUIDE_TIERS = (("guide", 100, ("docs/*.md",)),)

GUIDE_RULESET = (
    "checks:\n  docs-size:\n    limit: 100\n    tiers:\n"
    "      guide:\n        limit: 100\n        when: [\"docs/*.md\"]\n"
)

MEMBERS = ("file_cap", "docs_size", "script_cap")


class OneFormTests(TreeTests):
    """Issue #2310: one issue-arg form across the baselines
    surface. Every standing member's save in ONE baselines
    invocation runs under the one allowance: the form #1234
    banks (or claims) every member together, and an issue in
    no form is refused by every member together, in the same
    words, with nothing written. The members are exercised
    one at a time elsewhere in this suite; this specimen is
    the invocation shape a fresh seat first runs, so a future
    split of the surface that divided the form by baseline
    would fail here instead of taxing that seat a re-save
    cycle priced by refusal."""

    def setUp(self):
        super().setUp()
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(self.root, "design/prove_rules.yaml", GUIDE_RULESET)
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        sized(self.root, "docs/guide.md", 500)
        saved = docs_size(
            self.root, limit=100, tiers=GUIDE_TIERS, save_baseline=DOCS
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        sized(self.root, "src/big.gd", 11_000)
        saved = script_cap(self.root, save_baseline=SCRIPT)
        self.assertEqual(saved.status, "PASS", saved.lines)
        sized(self.root, "src/big.py", 200)
        sized(self.root, "docs/guide.md", 600)
        sized(self.root, "src/big.gd", 12_000)
        found = baselines_report(self.root)
        for member in MEMBERS:
            self.assertEqual(found.fields[member], "raise", found.lines)

    def entry(self, rel, path):
        for record in self.records(rel):
            if record.get("path") == path:
                return record
        raise AssertionError(f"no entry for {path} in {rel}")

    def test_one_form_banks_every_member_in_one_invocation(self):
        banked = baselines_report(
            self.root,
            save=True,
            allowance=("the specimen growth earned its size", "#2310"),
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(banked.fields["saved"], 3, banked.fields)
        for member in MEMBERS:
            self.assertEqual(banked.fields[member], "banked", banked.lines)
        for rel, path in (
            (CAP, "src/big.py"),
            (DOCS, "docs/guide.md"),
            (SCRIPT, "src/big.gd"),
        ):
            entry = self.entry(rel, path)
            self.assertEqual(entry["raises"][0]["issue"], "#2310", entry)
        found = baselines_report(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        for member in MEMBERS:
            self.assertEqual(found.fields[member], "current", found.lines)

    def test_a_formless_issue_refuses_every_member_together(self):
        before = {
            rel: (self.root / rel).read_bytes()
            for rel in (CAP, DOCS, SCRIPT)
        }
        refused = baselines_report(
            self.root,
            save=True,
            allowance=("the specimen growth earned its size", "2310"),
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["refused"], 3, refused.fields)
        for member in MEMBERS:
            self.assertEqual(refused.fields[member], "refused", refused.lines)
        naming = [
            line
            for line in refused.lines
            if "must name the authorising issue in the form #1234" in line
        ]
        self.assertEqual(len(naming), 3, refused.lines)
        for rel, data in before.items():
            self.assertEqual((self.root / rel).read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
