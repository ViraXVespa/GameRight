"""The receipts collector-composer (issue #1038): the
desk's collecting act, mechanized.

The proof the issue names, in the script's own hands:

- a window with known landings, receipted by hand in the
  pending file, composes the batch the desk sent by hand
  for that window — the composed text is the pending
  file's own content — with the shipped gate's PASS read
  through the script;
- a window with a deliberately missing merge, gated
  as it stands (--verify-only), fails the gate in the
  script's hands exactly as it fails by hand: the gate's
  verdict is printed, no batch is composed, the run is
  non-zero;
- in collect mode the missing merge is appended as a
  mechanical entry in the standing form — enumeration
  first, ``PR #NNN (merge <sha>)`` — the gate then
  passes, and the entry stands marked as the collector's
  with the gloss owed, never dressed as hand prose;
- a board that cannot be read stops the run before
  anything is appended or composed.

The board is a fake `gh` on PATH serving canned merged
PRs (it projects exactly the fields each caller asks
for, the real seam's shape); the gate is the real
`gameright status receipts-check`, so the verdicts are
the shipped gate's, not a double's.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "receipts-collect.py"

WATERMARK = "2026-12-17T00:00:00Z"
MERGES = [
    {"number": 201, "title": "First landing",
     "mergedAt": "2026-12-17T01:00:00Z",
     "mergeCommit": {"oid": "a" * 40}},
    {"number": 202, "title": "Second landing",
     "mergedAt": "2026-12-17T02:00:00Z",
     "mergeCommit": {"oid": "b" * 40}},
    {"number": 199, "title": "Before the window",
     "mergedAt": "2026-12-16T23:00:00Z",
     "mergeCommit": {"oid": "c" * 40}},
]

FAKE_GH = r'''
import json, os, sys
argv = sys.argv[1:]
if argv[:2] == ["pr", "list"]:
    records = json.loads(os.environ["FAKE_GH_MERGES"])
    fields = []
    if "--json" in argv:
        fields = argv[argv.index("--json") + 1].split(",")
    out = [{k: r[k] for k in fields if k in r} for r in records]
    print(json.dumps(out))
    sys.exit(0)
sys.exit(1)
'''


def _load():
    spec = importlib.util.spec_from_file_location("receipts_collect", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _hand_batch(numbers):
    lines = []
    for n in numbers:
        sha = {201: "a" * 40, 202: "b" * 40}[n]
        title = {201: "First landing", 202: "Second landing"}[n]
        lines.append(f"**PR #{n} (merge {sha})** — {title}, receipted by hand.")
        lines.append("")
    return "\n".join(lines)


@unittest.skipUnless(shutil.which("gameright"),
                     "gameright is not installed in this environment")
class CollectorComposerTests(unittest.TestCase):
    """The script end to end: fake board, the real gate."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        gh = bin_dir / "gh"
        gh.write_text(f"#!{sys.executable}\n" + FAKE_GH, encoding="utf-8")
        gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
        self.watermark = tmp / "receipts-last-send.txt"
        self.watermark.write_text(WATERMARK + "\n", encoding="utf-8")
        self.pending = tmp / "receipts-pending.md"
        self.batch_out = tmp / "batch.md"
        self.env = dict(os.environ)
        self.env["PATH"] = f"{bin_dir}:{self.env['PATH']}"
        self.env["FAKE_GH_MERGES"] = json.dumps(MERGES)
        self.tmp = tmp

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, *extra, gh=None):
        argv = [sys.executable, str(SCRIPT),
                "--repo", "ViraXVespa/GameRight",
                "--pending", str(self.pending),
                "--watermark", str(self.watermark),
                "--gameright", shutil.which("gameright"),
                "--batch-out", str(self.batch_out),
                *extra]
        if gh is not None:
            argv += ["--gh", str(gh)]
        return subprocess.run(argv, capture_output=True, text=True,
                              env=self.env, timeout=120)

    def test_complete_hand_batch_composes_and_passes(self):
        hand = _hand_batch([201, 202])
        self.pending.write_text(hand, encoding="utf-8")
        run = self._run()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("gate: PASS", run.stdout)
        self.assertIn("appended: nothing", run.stdout)
        composed = self.batch_out.read_text(encoding="utf-8")
        self.assertEqual(composed, hand)
        # the pre-window merge is never owed to this window
        self.assertNotIn("PR #199", run.stdout)

    def test_missing_merge_fails_the_gate_verify_only(self):
        self.pending.write_text(_hand_batch([201]), encoding="utf-8")
        run = self._run("--verify-only")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("the gate does not pass", run.stdout)
        self.assertIn("202", run.stdout)  # the gate names the missing merge
        self.assertFalse(self.batch_out.exists())
        # and nothing was appended behind the failure
        self.assertEqual(self.pending.read_text(encoding="utf-8"),
                         _hand_batch([201]))

    def test_collect_appends_mechanical_entry_then_passes(self):
        self.pending.write_text(_hand_batch([201]), encoding="utf-8")
        run = self._run()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        text = self.pending.read_text(encoding="utf-8")
        self.assertIn("Enumeration against the watermark", text)
        self.assertIn(f"**PR #202 (merge {'b' * 40})** — Second landing.", text)
        self.assertIn("Mechanical entry, appended by the collector", text)
        self.assertIn("appended mechanical entries for: PR #202", run.stdout)
        composed = self.batch_out.read_text(encoding="utf-8")
        self.assertEqual(composed, text)

    def test_unreadable_board_stops_before_any_write(self):
        self.pending.write_text(_hand_batch([201]), encoding="utf-8")
        bad = self.tmp / "badbin"
        bad.mkdir()
        gh = bad / "gh"
        gh.write_text(f"#!{sys.executable}\nimport sys; sys.exit(1)\n",
                      encoding="utf-8")
        gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
        run = self._run(gh=gh)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("the board could not be read", run.stdout)
        self.assertEqual(self.pending.read_text(encoding="utf-8"),
                         _hand_batch([201]))
        self.assertFalse(self.batch_out.exists())


class PureHelperTests(unittest.TestCase):
    def test_named_numbers_reads_both_checkable_forms(self):
        module = _load()
        self.assertEqual(
            module.named_numbers("PR #12 and PRs #13/#14, not 15"),
            {12, 13, 14})

    def test_stub_block_is_enumeration_first_and_claim_free(self):
        module = _load()
        block = module.stub_block(
            [{"number": 7, "title": "T", "sha": "x" * 40}], WATERMARK)
        self.assertLess(block.index("Enumeration against the watermark"),
                        block.index("**PR #7"))
        # no line may claim a merge in the gate's vocabulary
        # without its PR named on the same line
        for line in block.splitlines():
            if any(word in line.lower()
                   for word in ("merged", "merging", "landed")):
                self.assertIn("PR #", line)


if __name__ == "__main__":
    unittest.main()
