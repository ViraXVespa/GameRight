import json
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from gameright.prove import baselinerecords, baselines
from gameright.prove.filecap import file_cap
from test_baselinerecords_FoldTests import CAP, bank, write


class MergeCycleTests(unittest.TestCase):
    """Issue #2027's specimen, the decoupling priced
    against it: two banks off one head, carried as
    claims, chained at their merges in landing order.
    Each branch's ordinary save writes a claim — the
    decision unchained — so the unions carry claim files
    side by side and the fold reads clean at every union,
    no fork at either; the landing act on each merged
    tree (the check's own --landing-with save) chains
    the claim from the standing head, serially, and
    materializes the fold. No resolve record is written
    anywhere: the fork this specimen's earlier form
    manufactured (two chained raises off one head, cured
    by a later save) cannot form when nothing chains
    in-branch."""

    ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Records Test")
        self._git("config", "user.email", "records@example.invalid")
        write(self.root, "design/routes.yaml", self.ROUTES)
        write(self.root, ".gitignore", "design/file-cap-baseline.json\n")
        self._size(150)
        bank(
            self.root, CAP,
            {"path": "src/big.py", "bytes": 150},
            {"path": "src/big.py"},
        )
        self._commit("base: big.py banked at 150")

    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        if check and result.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed: {result.stdout} {result.stderr}"
            )
        return result

    def _size(self, count):
        write(self.root, "src/big.py", "x" * count)

    def _commit(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)

    def _save(self, pair):
        saved = file_cap(self.root, save_baseline=CAP, allow_raise=pair)
        self.assertEqual(saved.status, "PASS", saved.lines)

    def _land(self):
        landed = file_cap(
            self.root,
            save_baseline=CAP,
            allow_raise=("landing derivation", "#2027"),
            landing_with="HEAD",
        )
        self.assertEqual(landed.status, "PASS", landed.lines)

    def _records(self):
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        return [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(folder.glob("*.json"))
        ]

    def _fold_entry(self):
        payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        return next(e for e in payload if e.get("path") == "src/big.py")

    def test_two_claims_off_one_head_chain_at_their_landings(self):
        # Branch A banks its growth off the standing head
        # as a claim: the decision, unchained.
        self._git("checkout", "-b", "seat-a")
        self._size(200)
        self._save(("seat a growth", "#2027"))
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0][1]["entry"]["bytes"], 200)
        self._commit("seat-a: big.py at 200, claimed")
        # Branch B, off the same head, claims its own.
        self._git("checkout", "main")
        self._git("checkout", "-b", "seat-b")
        self._size(260)
        self._save(("seat b growth", "#2027"))
        self._commit("seat-b: big.py at 260, claimed")
        # A lands first: the union carries the claim file
        # beside the chain, the fold reads clean, and the
        # landing act chains the claim and materializes.
        self._git("checkout", "main")
        self._git("merge", "--no-edit", "seat-a")
        self.assertEqual(self._fold_entry()["bytes"], 200)
        self._land()
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual((claims, problem), ([], ""))
        self.assertEqual(self._fold_entry()["bytes"], 200)
        on_disk = json.loads((self.root / CAP).read_text())
        self.assertEqual(on_disk[0]["bytes"], 200)
        self._commit("landing: seat-a chained and materialized")
        # B lands second: its claim unions in beside the
        # chain A left — no fork at this union either —
        # and the landing act chains it from A's record,
        # in landing order.
        self._git("merge", "--no-edit", "seat-b", check=False)
        self._size(260)
        self._git("add", "src/big.py")
        self.assertEqual(self._fold_entry()["bytes"], 260)
        self._land()
        self._commit("landing: seat-b chained and materialized")
        self.assertEqual(self._fold_entry()["bytes"], 260)
        records = self._records()
        self.assertFalse(
            [r for r in records if r["kind"] == "resolve"],
            "no resolve record stands: nothing forked",
        )
        raises = sorted(
            (r for r in records if r["kind"] == "raise"),
            key=lambda r: r["entry"]["bytes"],
        )
        self.assertEqual(
            raises[1]["after"],
            [baselinerecords.record_digest(raises[0])],
        )


if __name__ == "__main__":
    unittest.main()
