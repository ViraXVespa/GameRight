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
from pathlib import Path

import pytest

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


@pytest.fixture()
def desk(tmp_path):
    """A desk directory: canned board, watermark, pending file."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(f"#!{sys.executable}\n" + FAKE_GH, encoding="utf-8")
    gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
    watermark = tmp_path / "receipts-last-send.txt"
    watermark.write_text(WATERMARK + "\n", encoding="utf-8")
    pending = tmp_path / "receipts-pending.md"
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    env["FAKE_GH_MERGES"] = json.dumps(MERGES)
    return {
        "tmp": tmp_path, "bin": bin_dir, "env": env,
        "watermark": watermark, "pending": pending,
        "gameright": shutil.which("gameright"),
    }


def _run(desk, *extra):
    if desk["gameright"] is None:
        pytest.skip("gameright is not installed in this environment")
    return subprocess.run(
        [sys.executable, str(SCRIPT),
         "--repo", "ViraXVespa/GameRight",
         "--pending", str(desk["pending"]),
         "--watermark", str(desk["watermark"]),
         "--gameright", desk["gameright"],
         "--batch-out", str(desk["tmp"] / "batch.md"),
         *extra],
        capture_output=True, text=True, env=desk["env"], timeout=120,
    )


def _hand_batch(numbers):
    lines = []
    for n in numbers:
        sha = {201: "a" * 40, 202: "b" * 40}[n]
        title = {201: "First landing", 202: "Second landing"}[n]
        lines.append(f"**PR #{n} (merge {sha})** — {title}, receipted by hand.")
        lines.append("")
    return "\n".join(lines)


def test_complete_hand_batch_composes_and_passes(desk):
    hand = _hand_batch([201, 202])
    desk["pending"].write_text(hand, encoding="utf-8")
    run = _run(desk)
    assert run.returncode == 0, run.stdout + run.stderr
    assert "gate: PASS" in run.stdout
    assert "appended: nothing" in run.stdout
    composed = (desk["tmp"] / "batch.md").read_text(encoding="utf-8")
    assert composed == hand
    # the pre-window merge is never owed to this window
    assert "PR #199" not in run.stdout


def test_missing_merge_fails_the_gate_verify_only(desk):
    desk["pending"].write_text(_hand_batch([201]), encoding="utf-8")
    run = _run(desk, "--verify-only")
    assert run.returncode != 0
    assert "the gate does not pass" in run.stdout
    assert "202" in run.stdout  # the gate names the missing merge
    assert not (desk["tmp"] / "batch.md").exists()
    # and nothing was appended behind the failure
    assert desk["pending"].read_text(encoding="utf-8") == _hand_batch([201])


def test_collect_appends_mechanical_entry_then_passes(desk):
    desk["pending"].write_text(_hand_batch([201]), encoding="utf-8")
    run = _run(desk)
    assert run.returncode == 0, run.stdout + run.stderr
    text = desk["pending"].read_text(encoding="utf-8")
    assert "Enumeration against the watermark" in text
    assert f"**PR #202 (merge {'b' * 40})** — Second landing." in text
    assert "Mechanical entry, appended by the collector" in text
    assert "appended mechanical entries for: PR #202" in run.stdout
    composed = (desk["tmp"] / "batch.md").read_text(encoding="utf-8")
    assert composed == text


def test_unreadable_board_stops_before_any_write(desk, tmp_path):
    desk["pending"].write_text(_hand_batch([201]), encoding="utf-8")
    bad = tmp_path / "badbin"
    bad.mkdir()
    gh = bad / "gh"
    gh.write_text(f"#!{sys.executable}\nimport sys; sys.exit(1)\n", encoding="utf-8")
    gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
    run = _run(desk, "--gh", str(gh))
    assert run.returncode != 0
    assert "the board could not be read" in run.stdout
    assert desk["pending"].read_text(encoding="utf-8") == _hand_batch([201])
    assert not (desk["tmp"] / "batch.md").exists()


def test_pure_helpers():
    module = _load()
    assert module.named_numbers("PR #12 and PRs #13/#14, not 15") == {12, 13, 14}
    block = module.stub_block(
        [{"number": 7, "title": "T", "sha": "x" * 40}], WATERMARK)
    assert block.index("Enumeration against the watermark") < block.index("**PR #7")
    assert "landed" not in block and "merged" not in block.replace("(merge", "")
