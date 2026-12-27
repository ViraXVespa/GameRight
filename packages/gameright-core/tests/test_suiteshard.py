"""suiteshard tests (issue #2090).

The partition exists so a broad suite's wall becomes its
slowest shard's: these tests pin the deal (deterministic,
union-exact, weight-balanced), the declaration read (a suite
shards only when its package declares suite_shards, with its
weights table beside the declaration), the concurrent run's
verdict shape (every shard reports, in shard order, a failing
shard failing the deal and landing its summary in the caller's
collection file), and the weights table's re-earn round trip.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.suiteshard import (
    deal,
    declared_shards,
    load_weights,
    run_shards,
    suite_modules,
)
from gameright.core.suiteshardemit import emit_weights

PASSING = (
    "import unittest\n\n"
    "class T(unittest.TestCase):\n"
    "    def test_ok(self):\n"
    "        self.assertTrue(True)\n"
)
FAILING = (
    "import unittest\n\n"
    "class T(unittest.TestCase):\n"
    "    def test_planted(self):\n"
    "        self.assertEqual(5, 4)\n"
)


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _package(tmp: str, shards: int | None = 4, seconds: int = 100) -> Path:
    """A fixture package: pyproject + tests dir under tmp/pkg."""
    root = Path(tmp) / "pkg"
    gameright = f"suite_seconds = {seconds}\n"
    if shards is not None:
        gameright += f"suite_shards = {shards}\n"
    _write(root, "pyproject.toml", "[tool.gameright]\n" + gameright)
    (root / "tests").mkdir(parents=True, exist_ok=True)
    return root


class DealTests(unittest.TestCase):
    def test_deal_is_union_exact_and_deterministic(self):
        modules = [f"test_m{i:02d}" for i in range(37)]
        weights = {m: float(37 - i) for i, m in enumerate(modules)}
        first = deal(modules, weights, 4)
        second = deal(list(reversed(modules)), weights, 4)
        self.assertEqual(first, second)
        dealt = [m for shard in first for m in shard]
        self.assertEqual(sorted(dealt), modules)
        self.assertEqual(len(dealt), len(set(dealt)))

    def test_deal_balances_by_weight_not_by_count(self):
        weights = {"test_big": 90.0}
        modules = ["test_big"] + [f"test_small{i}" for i in range(9)]
        weights.update({m: 1.0 for m in modules[1:]})
        shards = deal(modules, weights, 2)
        loads = [
            sum(weights[m] for m in shard) for shard in shards
        ]
        self.assertEqual(sorted(loads), [9.0, 90.0])
        self.assertEqual(shards[0] if loads[0] == 90.0 else shards[1],
                         ["test_big"])

    def test_unweighted_modules_take_the_median(self):
        weights = {"test_a": 10.0, "test_b": 30.0}
        shards = deal(["test_a", "test_b", "test_unweighed"], weights, 2)
        dealt = sorted(m for shard in shards for m in shard)
        self.assertEqual(dealt, ["test_a", "test_b", "test_unweighed"])

    def test_degenerate_deals(self):
        self.assertEqual(deal([], {}, 4), [])
        self.assertEqual(deal(["test_a"], {}, 4), [["test_a"]])
        self.assertEqual(deal(["test_b", "test_a"], {}, 1),
                         [["test_a", "test_b"]])


class DeclarationTests(unittest.TestCase):
    def test_declared_shards_reads_the_package_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _package(tmp, shards=3)
            declared = declared_shards(str(root / "tests"))
            self.assertIsNotNone(declared)
            count, weights_path = declared
            self.assertEqual(count, 3)
            self.assertEqual(weights_path, root / "shard-weights.json")

    def test_no_declaration_no_shards(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _package(tmp, shards=None)
            self.assertIsNone(declared_shards(str(root / "tests")))
            root = _package(tmp, shards=1)
            self.assertIsNone(declared_shards(str(root / "tests")))

    def test_load_weights_tolerates_absence_and_damage(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.json"
            self.assertEqual(load_weights(missing), {})
            damaged = _write(Path(tmp), "bad.json", "{not json")
            self.assertEqual(load_weights(damaged), {})
            good = _write(
                Path(tmp), "good.json",
                json.dumps({"weights": {"test_a": 2, "test_b": 1.5}}),
            )
            self.assertEqual(load_weights(good),
                             {"test_a": 2.0, "test_b": 1.5})


class RunShardsTests(unittest.TestCase):
    def _suite(self, tmp: str) -> Path:
        root = Path(tmp) / "suite"
        root.mkdir(parents=True)
        _write(root, "test_one.py", PASSING)
        _write(root, "test_two.py", PASSING)
        _write(root, "test_three.py", FAILING)
        return root

    def _environ(self, tmp: str) -> dict:
        env = dict(os.environ)
        src = str(Path(__file__).resolve().parents[1] / "src")
        prior = env.get("PYTHONPATH")
        env["PYTHONPATH"] = src + (os.pathsep + prior if prior else "")
        env["GAMERIGHT_FAILURE_SUMMARY"] = str(
            Path(tmp) / "collected.txt")
        env.pop("GITHUB_STEP_SUMMARY", None)
        return env

    def test_every_shard_reports_and_a_failure_fails_the_deal(self):
        with tempfile.TemporaryDirectory() as tmp:
            suite = self._suite(tmp)
            env = self._environ(tmp)
            exit_code, texts = run_shards(
                str(suite),
                ["test_one", "test_two", "test_three"],
                3, {}, label="fixture", environ=env,
            )
            self.assertEqual(exit_code, 1)
            self.assertEqual(len(texts), 3)
            joined = "".join(texts)
            self.assertEqual(joined.count("Ran 1 test"), 3)
            # Equal weights deal by name: test_three (the planted
            # failure) stands in the second shard, and its label
            # names it there.
            self.assertIn("[shard 2/3]", joined)
            collected = Path(tmp, "collected.txt").read_text(
                encoding="utf-8")
            self.assertIn("test_planted", collected)
            self.assertIn("fixture [shard 2/3]", collected)

    def test_a_passing_deal_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            suite = self._suite(tmp)
            exit_code, texts = run_shards(
                str(suite), ["test_one", "test_two"], 2, {},
                label="fixture", environ=self._environ(tmp),
            )
            self.assertEqual(exit_code, 0)
            self.assertEqual(len(texts), 2)


class EmitWeightsTests(unittest.TestCase):
    def test_round_trip_covers_every_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _package(tmp, shards=2, seconds=10)
            _write(root, "tests/test_one.py", PASSING)
            _write(root, "tests/test_two.py", PASSING)
            out = root / "shard-weights.json"
            weights = emit_weights(str(root / "tests"), out)
            self.assertEqual(sorted(weights), ["test_one", "test_two"])
            self.assertTrue(all(v > 0 for v in weights.values()))
            self.assertEqual(load_weights(out), weights)
            self.assertEqual(
                suite_modules(str(root / "tests")),
                ["test_one", "test_two"],
            )


if __name__ == "__main__":
    unittest.main()
