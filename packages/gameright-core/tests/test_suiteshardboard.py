"""suiteshardboard tests (issue #2414, GR #2207 stage 6).

The re-earn moved to the board point: these tests pin the
act that runs there — the discovery of the tree's sharded
suites under the aggregated step's rules, the agreeing set
collected from fed board logs by the emit's own refusal
rules (a log off the deal never prices a table, a set off
one deal never averages), the re-earn in place equal to the
emit's own output over the same logs, and the fallback: a
suite no fed log serves keeps its standing table,
byte-identical, and is named in the report.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.suiteshard import load_weights
from gameright.core.suiteshardboard import (
    agreeing_logs,
    reearn_tree,
    sharded_suites,
)
from gameright.core.suiteshardemit import emit_weights_from_board

PASSING = (
    "import unittest\n\n"
    "class T(unittest.TestCase):\n"
    "    def test_ok(self):\n"
    "        self.assertTrue(True)\n"
)
WEIGHTS = {"test_one": 50.0, "test_two": 30.0, "test_three": 20.0}
MODULES = ("test_one", "test_two", "test_three")


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _declare(root: Path, shards: int | None, seconds: int = 100):
    gameright = f"suite_seconds = {seconds}\n"
    if shards is not None:
        gameright += f"suite_shards = {shards}\n"
    _write(root, "pyproject.toml", "[tool.gameright]\n" + gameright)
    (root / "tests").mkdir(parents=True, exist_ok=True)


def _fixture_suite(root: Path, shards: int | None = 2,
                   table: bool = True):
    """A suite in the BoardEmitTests deal's shape: test_one
    (50) alone in shard 1, test_two (30) + test_three (20)
    dealt 50 in shard 2."""
    _declare(root, shards)
    for name in MODULES:
        _write(root, f"tests/{name}.py", PASSING)
    if table:
        _write(root, "shard-weights.json",
               json.dumps({"weights": WEIGHTS}))


def _board_log(shard_lines, suite: str, where: str) -> str:
    """A board log in the aggregated step's shape: the
    suite's sharded group carrying one Ran line per shard."""
    lines = [
        f"2026-01-01T00:01:00.0000000Z ##[group]Suite: {suite} "
        f"({where}) — sharded (ran concurrently)",
    ]
    for tests, seconds in shard_lines:
        lines.append(
            f"2026-01-01T00:02:00.0000000Z Ran {tests} tests "
            f"in {seconds}s")
        lines.append("2026-01-01T00:02:00.1000000Z OK")
    lines.append("2026-01-01T00:03:00.0000000Z ##[endgroup]")
    return "\n".join(lines)


class DiscoveryTests(unittest.TestCase):
    def test_discovers_root_then_packages_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree"
            (tree / "packages").mkdir(parents=True)
            _fixture_suite(tree)
            _fixture_suite(tree / "packages" / "pkg")
            _declare(tree / "packages" / "plain", None)
            found = sharded_suites(tree)
            self.assertEqual(
                [label for label, _, _ in found], ["root", "pkg"])
            self.assertEqual(found[0][1], tree / "tests")
            self.assertEqual(
                found[1][2],
                tree / "packages" / "pkg" / "shard-weights.json")

    def test_declared_suite_without_a_table_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree"
            (tree / "packages").mkdir(parents=True)
            _declare(tree, None)
            _fixture_suite(tree / "packages" / "pkg", table=False)
            self.assertEqual(sharded_suites(tree), [])


class AgreeingLogsTests(unittest.TestCase):
    def test_walks_past_refusals_and_caps_the_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "packages" / "pkg"
            _fixture_suite(root)
            where = "packages/pkg/tests"
            logs = [
                ("run-1", _board_log([(5, 25.0)], "pkg", where)),
                ("run-2", _board_log(
                    [(5, 25.0), (9, 150.0)], "pkg", where)),
                ("run-3", _board_log(
                    [(5, 100.0), (9, 50.0)], "pkg", where)),
                ("run-4", _board_log(
                    [(6, 25.0), (8, 150.0)], "pkg", where)),
                ("run-5", _board_log(
                    [(5, 50.0), (9, 75.0)], "pkg", where)),
                ("run-6", _board_log(
                    [(5, 50.0), (9, 75.0)], "pkg", where)),
            ]
            chosen = agreeing_logs(root / "tests", logs)
            self.assertEqual(
                [name for name, _ in chosen],
                ["run-2", "run-3", "run-5"])

    def test_no_log_on_the_deal_agrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "packages" / "pkg"
            _fixture_suite(root)
            logs = [("run-1", _board_log(
                [(5, 25.0)], "pkg", "packages/pkg/tests"))]
            self.assertEqual(agreeing_logs(root / "tests", logs), [])


class ReearnTreeTests(unittest.TestCase):
    def test_reearn_matches_the_emits_own_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "packages" / "pkg"
            _fixture_suite(root)
            log = _board_log(
                [(5, 25.0), (9, 150.0)], "pkg", "packages/pkg/tests")
            expected = emit_weights_from_board(
                str(root / "tests"), Path(tmp) / "expected.json",
                [("run-a", log)])
            lines = reearn_tree(Path(tmp), [("run-a", log)])
            self.assertEqual(load_weights(root / "shard-weights.json"),
                             expected)
            self.assertEqual(len(lines), 1)
            self.assertIn("pkg: re-earned from run-a", lines[0])

    def test_unserved_suite_keeps_its_table_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "packages" / "pkg"
            _fixture_suite(root)
            before = (root / "shard-weights.json").read_bytes()
            log = _board_log(
                [(5, 25.0), (9, 150.0)], "other",
                "packages/other/tests")
            lines = reearn_tree(Path(tmp), [("run-a", log)])
            self.assertEqual(
                (root / "shard-weights.json").read_bytes(), before)
            self.assertEqual(len(lines), 1)
            self.assertIn("the standing table deals", lines[0])

    def test_held_entry_kept_and_stale_entry_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree"
            (tree / "packages").mkdir(parents=True)
            _write(tree, "design/platform_cases.yaml",
                   "cases:\n  hold:\n    tests: "
                   "[\"packages/pkg/tests/test_held.py\"]\n")
            root = tree / "packages" / "pkg"
            _fixture_suite(root)
            _write(root, "tests/test_held.py", PASSING)
            table = json.loads(
                (root / "shard-weights.json").read_text(
                    encoding="utf-8"))
            table["weights"]["test_held"] = 7.0
            table["weights"]["test_gone"] = 3.0
            _write(root, "shard-weights.json", json.dumps(table))
            log = _board_log(
                [(5, 25.0), (9, 150.0)], "pkg", "packages/pkg/tests")
            lines = reearn_tree(tree, [("run-a", log)])
            weights = load_weights(root / "shard-weights.json")
            self.assertEqual(weights["test_one"], 25.0)
            self.assertEqual(weights["test_held"], 7.0)
            self.assertNotIn("test_gone", weights)
            self.assertEqual(len(lines), 1)
            self.assertIn("1 standing entries kept", lines[0])
            self.assertIn("1 entries for modules no longer",
                          lines[0])

    def test_no_logs_at_all_falls_back_per_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            _fixture_suite(Path(tmp) / "packages" / "pkg")
            lines = reearn_tree(Path(tmp), [])
            self.assertEqual(len(lines), 1)
            self.assertIn("pkg: no fed log carries its deal", lines[0])

    def test_root_and_package_reearn_from_one_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / "tree"
            (tree / "packages").mkdir(parents=True)
            _fixture_suite(tree)
            _fixture_suite(tree / "packages" / "pkg")
            log = (
                _board_log([(5, 25.0), (9, 150.0)], "root", "tests")
                + "\n"
                + _board_log([(5, 25.0), (9, 150.0)], "pkg",
                             "packages/pkg/tests"))
            lines = reearn_tree(tree, [("run-a", log)])
            self.assertEqual(len(lines), 2)
            self.assertTrue(all("re-earned from run-a" in line
                                for line in lines))
            self.assertEqual(
                load_weights(tree / "shard-weights.json")["test_one"],
                25.0)
            self.assertEqual(
                load_weights(tree / "packages" / "pkg"
                             / "shard-weights.json")["test_one"],
                25.0)


if __name__ == "__main__":
    unittest.main()
