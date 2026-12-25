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


class LedgerActFixture(unittest.TestCase):
    """A repo declaring a growth ledger, whose two
    landings each bank baseline growth with the authored
    half standing on the entry — and neither touches the
    ledger. The baseline conflict is the union's, the
    re-derivation is injected at its settled output, and
    the assembly seam is injected at its boundary: the
    fake performs the assembly's settled output (the two
    records appended through core's own append, the
    descriptions returned), because the assembly itself
    is the prove side's, pinned in its own suite — this
    suite stands alone with core installed, where no
    prove CLI exists to dispatch to."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchact-ledger-act-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.remote = self.tmp / "remote.git"
        subprocess.run(
            ["git", "init", "--bare", "-b", "main", str(self.remote)],
            check=True, capture_output=True,
        )
        seed = self.tmp / "seed"
        subprocess.run(["git", "init", "-b", "main", str(seed)], check=True, capture_output=True)
        self._ident(seed)
        _git(seed, "remote", "add", "origin", str(self.remote))
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 150, "raises": []},
        ]))
        _write(seed, LEDGER_REL, _ledger_text([LEDGER_SEED]))
        _write(seed, "src.txt", "one\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        self.base_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "-b", "feature")
        self._feature_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature landing")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        self._main_edit(seed)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        fired = watchverdict.apply_check_runs(self.state, REPO, PR, _runs(self.feature_sha, "success"))
        self.assertEqual([e["verdict"] for e in fired], ["green"])
        self.records: list[str] = []
        self.pr_read = {
            "number": PR,
            "mergeable": False,
            "mergeable_state": "dirty",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _feature_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 200, "raises": [BIG_RAISE]},
        ]))

    def _main_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 150, "raises": []},
            {"path": "src/other.py", "bytes": 180, "raises": [OTHER_RAISE]},
        ]))

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        # The derivation's settled output over the merged
        # tree: both landings' entries, each carrying its
        # authored half.
        _write(checkout, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 200, "raises": [BIG_RAISE]},
            {"path": "src/other.py", "bytes": 180, "raises": [OTHER_RAISE]},
        ]))
        return [CAP_REL], [], None

    def _assemble_ok(self, checkout):
        # The assembly's settled output, faked at the
        # seam's boundary: the two landings' records
        # appended to the standing ledger through core's
        # own textual append, their descriptions returned
        # the way the prove side's report names them.
        records = [
            {"baseline": CAP_REL, "path": "src/big.py",
             "from": 150, "to": 200,
             "reason": "alpha growth", "issue": "#111"},
            {"baseline": CAP_REL, "path": "src/other.py",
             "from": None, "to": 180,
             "reason": "beta entry", "issue": "#222"},
        ]
        target = Path(checkout) / LEDGER_REL
        merged = watchact._append_ledger_records_text(
            target.read_text(encoding="utf-8"), records
        )
        self.assertIsNotNone(merged)
        target.write_text(merged, encoding="utf-8")
        return [
            "design/file-cap-baseline.json: src/big.py 150 -> 200 "
            "— alpha growth (#111)",
            "design/file-cap-baseline.json: src/other.py None -> 180 "
            "— beta entry (#222)",
        ], None

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def act(self, **overrides):
        kwargs = {
            "pr_read": self.pr_read,
            "checkout": self.work,
            "rederive": self._rederive_ok,
            "record": self._record,
            "assemble_ledger": self._assemble_ok,
        }
        kwargs.update(overrides)
        return watchact.reconcile_act(self.state, self.entry, **kwargs)


class LedgerActTests(LedgerActFixture):
    def test_the_act_assembles_both_landings_records(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        records = json.loads((self.work / LEDGER_REL).read_text(encoding="utf-8"))
        self.assertEqual(
            [(r["path"], r["from"], r["to"]) for r in records],
            [
                ("src/old.py", 120, 150),
                ("src/big.py", 150, 200),
                ("src/other.py", None, 180),
            ],
        )
        self.assertEqual(records[1]["reason"], "alpha growth")
        self.assertEqual(records[2]["issue"], "#222")
        self.assertEqual(self._remote_head("feature"), outcome["head"])
        self.assertEqual(len(self.records), 1)
        self.assertIn("growth ledger assembled at landing", self.records[0])
        reconciled = [e for e in events if e.get("transition") == "reconciled"]
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(len(reconciled[0]["ledger_appended"]), 2)


class LedgerConflictActFixture(LedgerActFixture):
    """The old world's shape: both landings hand-appended
    their records to the ledger's tail, so the ledger
    itself conflicts on the merge. The union takes both;
    the assembly then finds every record already
    standing and appends nothing."""

    FEATURE_RECORD = {
        "baseline": CAP_REL, "path": "src/big.py",
        "from": 150, "to": 200,
        "reason": "alpha growth", "issue": "#111",
    }
    MAIN_RECORD = {
        "baseline": CAP_REL, "path": "src/other.py",
        "from": None, "to": 180,
        "reason": "beta entry", "issue": "#222",
    }

    def _feature_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 200, "raises": [BIG_RAISE]},
        ]))
        _write(seed, LEDGER_REL, _ledger_text([LEDGER_SEED, self.FEATURE_RECORD]))

    def _main_edit(self, seed):
        _write(seed, CAP_REL, _baseline_text([
            {"path": "src/big.py", "bytes": 150, "raises": []},
            {"path": "src/other.py", "bytes": 180, "raises": [OTHER_RAISE]},
        ]))
        _write(seed, LEDGER_REL, _ledger_text([LEDGER_SEED, self.MAIN_RECORD]))

    def _assemble_ok(self, checkout):
        # Both records already stand — the union carried
        # them — so the assembly appends nothing.
        return [], None


class LedgerConflictActTests(LedgerConflictActFixture):
    def test_a_hand_carried_ledger_conflict_unions_without_a_flag(self):
        events, outcome = self.act()
        self.assertTrue(outcome["acted"], outcome)
        records = json.loads((self.work / LEDGER_REL).read_text(encoding="utf-8"))
        self.assertEqual(
            [r["path"] for r in records],
            ["src/old.py", "src/big.py", "src/other.py"],
        )
        transitions = [e.get("transition") for e in events]
        self.assertNotIn(watchverdict.FLAG_TRANSITION, transitions)
        self.assertIn("growth ledger reconciled at landing", self.records[0])
