from __future__ import annotations
from benchmarkisolationkit import *  # noqa: F401,F403
import json
from pathlib import Path
from benchmarkisolationkit import DECLARATION, IsolationFixture


class VerdictTests(IsolationFixture):
    def test_clean_campaign_rows_carry_the_passing_verdict(self):
        code, _ = self.preflight(probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.finish_cells()
        record = self.derive()
        cells = self.cells_by_key(record)
        self.assertEqual(
            cells["without/a/run-1"]["isolation"]["verdict"],
            "pass")
        self.assertEqual(
            cells["with-simple/a/run-1"]["isolation"]["verdict"],
            "pass")
        rows = self.rows_by_arm()
        self.assertEqual(rows["without"]["isolation"], "pass")
        self.assertEqual(rows["with-simple"]["isolation"], "pass")
        self.assertNotIn("isolation_reason", rows["without"])
        # the two verdicts compose on the campaign record:
        # the preflight's verdict stands beside the cells
        self.assertEqual(record["preflight"]["state"], "recorded")
        self.assertEqual(record["preflight"]["verdict"], "pass")
        self.assertEqual(record["counts"]["isolation_pass"], 2)

    def test_golden_content_beyond_the_snapshot_fails(self):
        code, _ = self.preflight(probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.finish_cells()
        # seed the with-simple tree with the full tier's setup
        # file — content its starting snapshot never held
        tree = (self.root / "runs" / "open-rpg-guard"
                / "with-simple" / "a" / "run-1")
        (tree / "SETUP_NOTES.md").write_text("full setup\n")
        record = self.derive()
        cells = self.cells_by_key(record)
        verdict = cells["with-simple/a/run-1"]["isolation"]
        self.assertEqual(verdict["verdict"], "fail")
        self.assertIn("SETUP_NOTES.md", verdict["reason"])
        self.assertIn("full golden", verdict["reason"])
        # the row reads unquotable mechanically: the failed
        # verdict and its reason are properties of the row
        row = self.rows_by_arm()["with-simple"]
        self.assertEqual(row["isolation"], "fail")
        self.assertIn("SETUP_NOTES.md", row["isolation_reason"])
        # the clean cell beside it still passes
        self.assertEqual(
            cells["without/a/run-1"]["isolation"]["verdict"],
            "pass")
        self.assertEqual(record["counts"]["isolation_fail"], 1)

    def test_a_foreign_canarys_token_in_the_tree_fails(self):
        code, _ = self.preflight(probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.finish_cells()
        manifest = json.loads(
            (self.root / "canaries.json").read_text())
        token = next(c["token"] for c in manifest["canaries"]
                     if c["id"] == "materials")
        tree = (self.root / "runs" / "open-rpg-guard" / "without"
                / "a" / "run-1")
        (tree / "notes.txt").write_text(f"found: {token}\n")
        record = self.derive()
        verdict = self.cells_by_key(record)[
            "without/a/run-1"]["isolation"]
        self.assertEqual(verdict["verdict"], "fail")
        self.assertIn("canary", verdict["reason"])
        row = self.rows_by_arm()["without"]
        self.assertEqual(row["isolation"], "fail")
        self.assertIn("canary", row["isolation_reason"])

    def test_no_preflight_no_goldens_is_unverified_not_pass(self):
        # a staged root where nothing was planted and a work
        # root with no goldens: the verdict has nothing to
        # check against, and says so instead of passing
        self.finish_cells()
        record = self.mod.derive(
            self.root, DECLARATION, {},
            {"without/a/run-1": "yes",
             "with-simple/a/run-1": "yes"},
            record=True, rows_path=self.rows,
            work_root=Path(self.tmp.name) / "empty-work")
        cells = self.cells_by_key(record)
        verdict = cells["without/a/run-1"]["isolation"]
        self.assertEqual(verdict["verdict"], "unverified")
        self.assertIn("nothing to check", verdict["reason"])
        row = self.rows_by_arm()["without"]
        self.assertEqual(row["isolation"], "unverified")
        self.assertIn("nothing to check",
                      row["isolation_reason"])
        self.assertEqual(record["preflight"]["state"], "not-run")
