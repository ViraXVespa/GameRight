from __future__ import annotations
from benchmarkcampaignkit import *  # noqa: F401,F403
import contextlib
import hashlib
import io
import json
from pathlib import Path
from benchmarkcampaignkit import CampaignFixture, DECLARATION, ROOT


class RowDerivationTests(CampaignFixture):
    def test_rows_match_the_usage_records_figure_for_figure(self):
        record = self.derive(verdicts={"without/a/run-1": "yes",
                                       "with-simple/a/run-1": "no"})
        cells = self.cells_by_key(record)
        row = cells["without/a/run-1"]["row"]
        self.assertEqual(row["input_tokens"], 100)
        self.assertEqual(row["output_tokens"], 10)
        self.assertEqual(row["total_tokens"], 110)
        self.assertEqual(row["instrument"], "grok-usage")
        self.assertEqual(row["agent_id"], "session-without-a-1")
        self.assertEqual(row["turns"], 2)
        self.assertTrue(cells["without/a/run-1"]["row_appended"])
        self.assertTrue(cells["with-simple/a/run-1"]["row_appended"])
        rows = [json.loads(line) for line in
                self.rows.read_text().splitlines() if line.strip()]
        self.assertEqual(len(rows), 2)
        by_arm = {r["arm"]: r for r in rows}
        plain = by_arm["without"]
        self.assertEqual(plain["input_tokens"], 100)
        self.assertEqual(plain["total_tokens"], 110)
        self.assertIs(plain["success"], True)
        self.assertEqual(plain["env_cli"], "absent")
        self.assertEqual(plain["env_mcp"], "absent")
        self.assertEqual(plain["gameright_version"], "0.3.0")
        self.assertEqual(plain["env_godot"], "4.7.2.stable.test")
        canonical = hashlib.sha256(
            (ROOT / "state" / "benchmarks" / "subjects" / "open-rpg-guard"
             / "job-prompt-a.txt").read_bytes()).hexdigest()
        self.assertEqual(plain["prompt_sha256"], canonical)
        with_arm = by_arm["with-simple"]
        self.assertEqual(with_arm["input_tokens"], 55)
        self.assertIs(with_arm["success"], False)
        self.assertEqual(with_arm["env_mcp"], "verified")
        self.assertEqual(with_arm["env_mcp_mechanism"],
                         "stdio direct attach")
        self.assertEqual(with_arm["env_mcp_evidence"]["catalog_count"],
                         96)

    def test_no_verdict_no_row_but_figures_stand(self):
        record = self.derive()
        cell = self.cells_by_key(record)["without/a/run-1"]
        self.assertEqual(cell["row"]["total_tokens"], 110)
        self.assertFalse(cell["row_appended"])
        self.assertIn("verdict", cell["row_blocker"])
        self.assertFalse(self.rows.exists())

    def test_second_derivation_appends_nothing_twice(self):
        verdicts = {"without/a/run-1": "yes",
                    "with-simple/a/run-1": "no"}
        self.derive(verdicts=verdicts)
        record = self.derive(verdicts=verdicts)
        cell = self.cells_by_key(record)["without/a/run-1"]
        self.assertFalse(cell["row_appended"])
        self.assertIn("already stands", cell["row_blocker"])
        self.assertEqual(record["counts"]["rows_appended"], 0)
        rows = [line for line in self.rows.read_text().splitlines()
                if line.strip()]
        self.assertEqual(len(rows), 2)

    def test_without_record_flag_rows_do_not_append(self):
        record = self.derive(verdicts={"without/a/run-1": "yes"},
                             record=False)
        cell = self.cells_by_key(record)["without/a/run-1"]
        self.assertFalse(cell["row_appended"])
        self.assertIn("--record", cell["row_blocker"])
        self.assertFalse(self.rows.exists())


class DeclarationAndCliTests(CampaignFixture):
    def test_declaration_refuses_an_arm_outside_the_vocabulary(self):
        bad = dict(DECLARATION, cells=[{"arm": "sideways",
                                        "prompt": "a", "runs": 1}])
        with self.assertRaises(ValueError):
            self.mod.expand_cells(bad)

    def test_cli_writes_the_record_and_refuses_unknown_cells(self):
        campaign_file = Path(self.tmp.name) / "campaign.json"
        campaign_file.write_text(json.dumps(DECLARATION))
        out = Path(self.tmp.name) / "state.json"
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            code = self.mod.main([
                "derive", "--staged-root", str(self.root),
                "--campaign", str(campaign_file),
                "--out", str(out)])
        self.assertEqual(code, 0)
        record = json.loads(out.read_text())
        self.assertEqual(record["kind"], "campaign-state")
        with contextlib.redirect_stderr(io.StringIO()):
            code = self.mod.main([
                "derive", "--staged-root", str(self.root),
                "--campaign", str(campaign_file),
                "--note", "without/a/run-9=not a declared cell"])
        self.assertEqual(code, 1)
