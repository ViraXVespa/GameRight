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
    """Issue #1537's specimen, replayed at the merge level:
    a seat branch absorbing main landings mid-cycle, its
    baseline claim re-written at each. Each merge-up unions
    two records chaining from the same head — the dead
    branch the claim chain once could not walk past — and
    the seat's next ordinary save cures the fork in its
    own act (GR #1874's append path), no hand cure."""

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

    def _bank(self, pair):
        saved = file_cap(self.root, save_baseline=CAP, allow_raise=pair)
        self.assertEqual(saved.status, "PASS", saved.lines)

    def _resolve_records(self):
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        found = []
        for path in sorted(folder.glob("*.json")):
            if json.loads(path.read_text(encoding="utf-8"))["kind"] == "resolve":
                found.append(path.name)
        return found

    def test_repeated_merge_ups_fork_and_the_saves_cure_them(self):
        self._git("checkout", "-b", "seat")
        cycles = [(200, 260, 320), (380, 440, 500)]
        for i, (seat_size, main_size, next_size) in enumerate(cycles, 1):
            # The seat banks its growth from the head it
            # stands on; main lands its own growth from the
            # same head, mid-cycle.
            self._size(seat_size)
            self._bank((f"seat growth {i}", "#1479"))
            self._commit(f"seat: big.py at {seat_size}")
            self._git("checkout", "main")
            self._size(main_size)
            self._bank((f"main growth {i}", "#1479"))
            self._commit(f"main landing {i}: big.py at {main_size}")
            self._git("checkout", "seat")
            self._git(
                "merge", "--no-commit", "--no-ff", "main", check=False
            )
            # The union stands forked: two heads on the one
            # entry, the fold naming it in its own words.
            _payload, _heads, problem = baselinerecords.fold_baseline(
                self.root, CAP
            )
            self.assertIn("fork", problem)
            self.assertIn("2 standing heads", problem)
            # The seat settles its source file and saves:
            # the save itself cures the fork, no hand cure.
            self._size(next_size)
            self._bank((f"seat re-claim {i}", "#1479"))
            payload, _heads, problem = baselinerecords.fold_baseline(
                self.root, CAP
            )
            self.assertEqual(problem, "")
            entry = next(
                e for e in payload if e.get("path") == "src/big.py"
            )
            self.assertEqual(entry["bytes"], next_size)
            self.assertGreaterEqual(len(self._resolve_records()), i)
            self._commit(f"seat cycle {i}: re-claimed at {next_size}")


if __name__ == "__main__":
    unittest.main()
