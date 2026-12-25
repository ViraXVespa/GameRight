from __future__ import annotations
from watchactkit import *  # noqa: F401,F403
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, watch, watchact, watchverdict
from watchactkit import PR, REPO, _git, _runs, _write


CAP_REL = "design/file-cap-baseline.json"


LEDGER_REL = "design/baseline-growth.json"


LEDGER_SEED = {
    "baseline": CAP_REL,
    "path": "src/old.py",
    "from": 120,
    "to": 150,
    "reason": "the seed landing's growth",
    "issue": "#100",
}


BIG_RAISE = {"from": 150, "to": 200, "reason": "alpha growth", "issue": "#111"}


OTHER_RAISE = {"from": None, "to": 180, "reason": "beta entry", "issue": "#222"}


def _baseline_text(entries):
    return json.dumps(entries) + "\n"


def _ledger_text(records):
    return json.dumps(records, indent=2) + "\n"


class LedgerUnionTests(unittest.TestCase):
    """The ledger union (issue #760): ours stands
    verbatim, theirs' new records append after it; a
    record both sides carry stands once; a side that is
    not a list of records is refused."""

    def test_two_appends_union_in_order(self):
        ours = _ledger_text([LEDGER_SEED, {**LEDGER_SEED, "path": "src/a.py"}])
        theirs = _ledger_text([LEDGER_SEED, {**LEDGER_SEED, "path": "src/b.py"}])
        merged = watchact._union_ledger_text(ours, theirs)
        records = json.loads(merged)
        self.assertEqual(
            [r["path"] for r in records],
            ["src/old.py", "src/a.py", "src/b.py"],
        )
        # Ours' standing bytes are history: the union is
        # ours' text through its last standing record,
        # with the new record appended after it.
        self.assertTrue(merged.startswith(ours[: ours.rfind("}") + 1]))

    def test_a_record_both_sides_carry_stands_once(self):
        text = _ledger_text([LEDGER_SEED])
        self.assertEqual(watchact._union_ledger_text(text, text), text)

    def test_a_side_that_is_not_a_ledger_is_refused(self):
        good = _ledger_text([LEDGER_SEED])
        self.assertIsNone(watchact._union_ledger_text(good, '{"not": "a list"}\n'))
        self.assertIsNone(watchact._union_ledger_text(good, "not json\n"))
        self.assertIsNone(watchact._union_ledger_text(good, '["a string"]\n'))


class DefaultAssembleLedgerTests(unittest.TestCase):
    """The assembly seam's composition (issue #760): the
    dispatch is the prove side's own assembly against
    the landing's merge base; a tree with no ledger
    dispatches nothing."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-ledger-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.commands: list[list[str]] = []

    def _run(self, stdout="", rc=0):
        def fake_run(command, **kwargs):
            self.commands.append(list(command))
            return SimpleNamespace(returncode=rc, stdout=stdout, stderr="")

        with mock.patch.object(watchact.subprocess, "run", fake_run):
            return watchact.default_assemble_ledger(self.tmp, "base-sha")

    def test_no_ledger_dispatches_nothing(self):
        def forbidden(command, **kwargs):
            raise AssertionError("no dispatch without a ledger")

        with mock.patch.object(watchact.subprocess, "run", forbidden):
            self.assertEqual(
                watchact.default_assemble_ledger(self.tmp, "base-sha"),
                ([], None),
            )

    def test_the_dispatch_carries_the_merge_base(self):
        _write(self.tmp, LEDGER_REL, "[]\n")
        stdout = (
            "growth ledger: appended design/file-cap-baseline.json: "
            "src/big.py 150 -> 200 — alpha growth (#111)\n"
            "growth ledger: 1 record(s) assembled at landing\n"
            "RESULT PASS\n"
        )
        appended, refusal = self._run(stdout=stdout)
        self.assertIsNone(refusal)
        self.assertEqual(
            appended,
            ["design/file-cap-baseline.json: src/big.py 150 -> 200 "
             "— alpha growth (#111)"],
        )
        self.assertEqual(len(self.commands), 1)
        command = self.commands[0]
        self.assertIn("--assemble-ledger", command)
        self.assertEqual(command[command.index("--assemble-ledger") + 1], "base-sha")

    def test_a_refusing_assembly_comes_back_as_the_refusal(self):
        _write(self.tmp, LEDGER_REL, "[]\n")
        stdout = (
            "growth ledger: the assembly at landing refused, and "
            "nothing was written:\n"
            "design/file-cap-baseline.json: src/big.py rose from "
            "150 bytes to 200 bytes, and no raise record standing "
            "on the entry covers the move\n"
            "RESULT FAIL\n"
        )
        _appended, refusal = self._run(stdout=stdout, rc=1)
        self.assertIsNotNone(refusal)
        self.assertIn("the growth ledger assembly at landing refused", refusal)
        self.assertIn("no raise record standing on the entry", refusal)
