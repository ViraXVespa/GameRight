"""The scoped save (issue #2841): a save run from a change's
own tree judges against the union of the claims standing in
that change — the merge base's records, the change's own
side (HEAD with the working copy folded in), and the base
ref's records as they now stand — and mints only what the
union does not cover. The whole-tree form, which mints a
record for every grown entry in the tree under the running
change's pair, stands only where the weekly consolidation
act's charter invokes it: the baselines report's save.

The specimen geometry is DepthDriver's, read firsthand by
that desk: a long-lived change whose working baseline is
its fork point's copy, while the base side has since
banked growth of its own on another entry. The seat's save
used to harvest that entry under the seat's pair (131
records minted from one tree, 128 for files the change
never touched); the landing derivation over the same tree
minted exactly the change's own record. The two now read
the same."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from gameright.prove.prove import file_cap
from gameright.prove.baselinereport import baselines_report

from filecapbasekit import PY_ROUTES, git, sized, write

BASELINE = "design/file-cap-baseline.json"
R0 = {
    "from": 100,
    "to": 150,
    "reason": "the standing record",
    "issue": "#873",
}
R1 = {
    "from": 150,
    "to": 190,
    "reason": "a sibling landing's growth",
    "issue": "#999",
}
PAIR = ("the change's own growth, declared", "#2841")


class ScopedSaveTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(
            self.root,
            "design/prove_rules.yaml",
            "checks:\n  file-cap:\n    change-base: moved-base\n",
        )
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")

    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)

    def _head(self) -> str:
        import subprocess

        return subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def _write_baseline(self, records: list) -> None:
        write(self.root, BASELINE, json.dumps(records, indent=2) + "\n")

    def _baseline(self) -> list:
        return json.loads((self.root / BASELINE).read_text("utf-8"))

    def _entry(self, path: str) -> dict:
        for record in self._baseline():
            if record.get("path") == path:
                return record
        raise AssertionError(f"no entry for {path}")

    def _seat_tree(self) -> None:
        """The fork point records alpha and beta at 150; the
        base side then banks beta's growth to 190 under its
        own record and stands as the moved-base ref; the
        seat's tree carries beta's grown file with the fork
        point's baseline, and grows alpha — its own change —
        to 180, uncommitted."""
        sized(self.root, "src/alpha.py", 150)
        sized(self.root, "src/beta.py", 150)
        self._write_baseline(
            [
                {"path": "src/alpha.py", "bytes": 150},
                {"path": "src/beta.py", "bytes": 150, "raises": [R0]},
            ]
        )
        self._commit_all("the fork point")
        fork = self._head()
        sized(self.root, "src/beta.py", 190)
        self._write_baseline(
            [
                {"path": "src/alpha.py", "bytes": 150},
                {
                    "path": "src/beta.py",
                    "bytes": 190,
                    "raises": [R0, R1],
                },
            ]
        )
        self._commit_all("the base banks beta's growth")
        git(self.root, "branch", "moved-base")
        git(self.root, "checkout", "-q", fork)
        git(self.root, "checkout", "moved-base", "--", "src/beta.py")
        sized(self.root, "src/alpha.py", 180)

    def test_a_seat_save_mints_only_the_changes_own_records(self):
        self._seat_tree()
        found = file_cap(
            self.root, save_baseline=BASELINE, allow_raise=PAIR
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields.get("save_form"), "scoped")
        alpha = self._entry("src/alpha.py")
        self.assertEqual(alpha["bytes"], 180)
        self.assertEqual(len(alpha["raises"]), 1)
        self.assertEqual(alpha["raises"][0]["from"], 150)
        self.assertEqual(alpha["raises"][0]["to"], 180)
        self.assertEqual(alpha["raises"][0]["issue"], "#2841")
        beta = self._entry("src/beta.py")
        self.assertEqual(beta["bytes"], 190)
        # Beta's growth stands under the base side's own
        # record, carried from the union — the save mints
        # nothing for a file the change never touched.
        self.assertEqual(beta["raises"], [R0, R1])

    def test_the_weekly_acts_save_keeps_the_whole_tree_form(self):
        self._seat_tree()
        banked = baselines_report(self.root, save=True, allowance=PAIR)
        self.assertEqual(banked.status, "PASS", banked.lines)
        beta = self._entry("src/beta.py")
        self.assertEqual(beta["bytes"], 190)
        minted = [
            record
            for record in beta["raises"]
            if record.get("issue") == "#2841"
        ]
        # The chartered invocation judges against the
        # working baseline alone: beta's growth mints under
        # the act's own pair, as the whole-tree form stands.
        self.assertEqual(len(minted), 1)
        self.assertEqual(minted[0]["from"], 150)
        self.assertEqual(minted[0]["to"], 190)

    def test_an_unreadable_change_base_refuses_the_seat_save(self):
        self._seat_tree()
        write(
            self.root,
            "design/prove_rules.yaml",
            "checks:\n  file-cap:\n    change-base: no-such-ref\n",
        )
        before = (self.root / BASELINE).read_text("utf-8")
        found = file_cap(
            self.root, save_baseline=BASELINE, allow_raise=PAIR
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            found.fields["error"], "change-claims-unreadable"
        )
        self.assertEqual(
            (self.root / BASELINE).read_text("utf-8"), before
        )


if __name__ == "__main__":
    unittest.main()
