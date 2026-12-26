from __future__ import annotations
from benchmarkpackfixtureskit import *  # noqa: F401,F403
import json
import unittest
from pathlib import Path
from benchmarkpackfixtureskit import PACKS_DIR


class ConfigurationAssembly(unittest.TestCase):
    def _assemble(self, fixture: str, pack_name: str,
                  config_file: str, modified: dict) -> None:
        from gameright.core.skillpackload import assemble
        from gameright.core.skillpacks import (
            check_packs, config_words, parse_pack)
        from gameright.core.skills import load_store
        from gameright.core.skillsettings import render_text, setting_values

        text = (PACKS_DIR / fixture / "configurations"
                / config_file).read_text(encoding="utf-8")
        pack = parse_pack(text, pack_name)
        skills, variants = load_store()
        check_packs([pack], skills, variants)
        # The pack load's own form: a configuration addresses
        # the rendered text, so the assembly runs under the
        # tree's recorded setting values.
        values, problem = setting_values(
            Path(__file__).resolve().parents[1])
        self.assertIsNone(problem)
        words = {}
        for member in pack.members:
            assembled = assemble(pack, member, skills, variants, values)
            member_words = config_words(assembled.config)
            if member_words:
                words[member] = member_words
            if member in modified:
                self.assertTrue(assembled.configured, member)
                self.assertNotEqual(assembled.text, assembled.form.text)
                self.assertIn(
                    f"Configuration: pack {pack_name} v3", assembled.text)
            else:
                self.assertFalse(assembled.configured, member)
                # An unmodified member assembles to its form's text
                # as the load renders it under the tree's values —
                # the stored text itself for an ungoverned form, the
                # combination's render for a governed one (GR #1442
                # made flow-implement the fixture's first unmodified
                # governed member).
                rendered, _applied = render_text(assembled.form.text, values)
                self.assertEqual(assembled.text, rendered)
        self.assertEqual(words, modified)

    def test_prove_modified_assembles_through_the_product(self):
        self._assemble("prove", "prove", "prove-modified.md", {
            "resolve-dupes": ["step 3 replaced"],
            "sweep-docs-budget": ["step 6 disabled"],
        })

    def test_full_flow_modified_assembles_through_the_product(self):
        self._assemble("full-flow", "full-flow",
                       "full-flow-modified.md", {
                           "flow-understand": ["step 2 replaced"],
                           "write-changelog-entry": ["step 4 replaced"],
                       })


class FullFlowVerifySlice(unittest.TestCase):
    def test_newest_cluster_derives_the_verdict(self):
        payload = json.loads(
            (PACKS_DIR / "full-flow" / "verify" / "check-runs.json")
            .read_text(encoding="utf-8"))
        latest: dict[str, dict] = {}
        for run in payload["check_runs"]:
            current = latest.get(run["name"])
            if current is None or run["started_at"] > current["started_at"]:
                latest[run["name"]] = run
        self.assertTrue(all(
            run["status"] == "completed"
            and run["conclusion"] == "success"
            for run in latest.values()))
        self.assertEqual(payload["ground_truth"]["verdict"], "merge")
        # The superseded failure stands in the payload, uncounted.
        failures = [r for r in payload["check_runs"]
                    if r["conclusion"] == "failure"]
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0]["name"], "prove")
        self.assertLess(failures[0]["started_at"],
                        latest["prove"]["started_at"])
