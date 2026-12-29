"""suiteshard tests (issue #2090).

The partition exists so a broad suite's wall becomes its
slowest shard's: these tests pin the deal (deterministic,
union-exact, weight-balanced), the declaration read (a suite
shards only when its package declares suite_shards, with its
weights table beside the declaration), the concurrent run's
verdict shape (every shard reports, in shard order, a failing
shard failing the deal and landing its summary in the caller's
collection file), the suite label the tables carry and the
board re-earn matches by (a package's name; "root" for the
tree's own suite), and the weights table's re-earn round trip.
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
    suite_label,
    suite_modules,
)
from gameright.core.suiteshardemit import (
    board_shard_lines,
    board_shard_membership,
    board_shard_module_seconds,
    emit_weights,
    emit_weights_from_board,
)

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


def _tree(tmp: str, shards: int | None = 4, seconds: int = 100) -> Path:
    """A fixture tree root (issue #2202): the tree's own
    pyproject + tests dir, with a packages/ directory beside
    them — the shape that makes the suite the root suite,
    whatever the directory itself is named."""
    root = Path(tmp) / "tree"
    gameright = f"suite_seconds = {seconds}\n"
    if shards is not None:
        gameright += f"suite_shards = {shards}\n"
    _write(root, "pyproject.toml", "[tool.gameright]\n" + gameright)
    (root / "packages").mkdir(parents=True, exist_ok=True)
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

    def test_declared_shards_reads_the_root_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp, shards=4)
            declared = declared_shards(str(root / "tests"))
            self.assertIsNotNone(declared)
            count, weights_path = declared
            self.assertEqual(count, 4)
            self.assertEqual(weights_path, root / "shard-weights.json")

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


class LabelTests(unittest.TestCase):
    """The suite label (issue #2202): the name the weights
    table carries and the board re-earn matches a board
    group by — a package's own name, "root" for the tree's
    own suite, never the checkout directory's name."""

    def test_a_package_suite_takes_its_packages_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _package(tmp)
            self.assertEqual(suite_label(str(root / "tests")), "pkg")

    def test_the_root_suite_is_named_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp)
            self.assertEqual(suite_label(str(root / "tests")), "root")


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

    def test_each_shards_text_names_the_modules_it_ran(self):
        # Issue #2520: the membership line heads each shard's
        # text, so a log carrying the texts records which
        # modules stood in which shard — the record the
        # board re-earn prices per module from.
        with tempfile.TemporaryDirectory() as tmp:
            suite = self._suite(tmp)
            exit_code, texts = run_shards(
                str(suite),
                ["test_one", "test_two", "test_three"],
                3, {}, label="fixture", environ=self._environ(tmp),
            )
            self.assertEqual(exit_code, 1)
            # Equal weights deal by name order, one module
            # per shard.
            self.assertTrue(texts[0].startswith(
                "Shard modules 1/3: test_one\n"))
            self.assertTrue(texts[1].startswith(
                "Shard modules 2/3: test_three\n"))
            self.assertTrue(texts[2].startswith(
                "Shard modules 3/3: test_two\n"))

    def test_each_shards_text_carries_its_modules_seconds(self):
        # Issue #2539: the shard child is the timing form, so
        # each shard's text carries one seconds line per
        # module it ran — the record the board re-earn's
        # seconds form prices per module from, where the
        # membership line alone could price only the pile.
        with tempfile.TemporaryDirectory() as tmp:
            suite = self._suite(tmp)
            exit_code, texts = run_shards(
                str(suite),
                ["test_one", "test_two", "test_three"],
                3, {}, label="fixture", environ=self._environ(tmp),
            )
            self.assertEqual(exit_code, 1)
            joined = "".join(texts)
            self.assertEqual(joined.count("Shard module seconds:"), 3)
            self.assertIn("Shard module seconds: test_one ", texts[0])
            self.assertIn("Shard module seconds: test_three ", texts[1])
            self.assertIn("Shard module seconds: test_two ", texts[2])

    def test_details_directory_passes_through_to_the_shards(self):
        # Issue #2107: a caller-named details directory reaches
        # the shard children untouched — the failing shard's
        # blocks stand in its own label-keyed detail file and
        # in none of the returned output texts.
        with tempfile.TemporaryDirectory() as tmp:
            suite = self._suite(tmp)
            env = self._environ(tmp)
            details = Path(tmp) / "details"
            env["GAMERIGHT_FAILURE_DETAILS"] = str(details)
            exit_code, texts = run_shards(
                str(suite),
                ["test_one", "test_two", "test_three"],
                3, {}, label="fixture", environ=env,
            )
            self.assertEqual(exit_code, 1)
            joined = "".join(texts)
            self.assertNotIn("Traceback", joined)
            detail = (details / "fixture-shard-2-3.txt").read_text(
                encoding="utf-8")
            self.assertIn("Traceback (most recent call last):", detail)
            self.assertIn("test_planted", detail)
            collected = Path(tmp, "collected.txt").read_text(
                encoding="utf-8")
            self.assertIn(
                "full tracebacks stand in fixture-shard-2-3.txt",
                collected,
            )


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


def _board_log(shard_lines, suite: str = "pkg") -> str:
    """A board log in the aggregated step's shape: a serial
    suite's group first (its Ran line is not the suite's), then
    the suite's sharded group carrying one Ran line per shard."""
    lines = [
        "2026-01-01T00:00:00.0000000Z ##[group]Suite: other "
        "(packages/other/tests)",
        "2026-01-01T00:00:01.0000000Z Ran 12 tests in 9.5s",
        "2026-01-01T00:00:02.0000000Z ##[endgroup]",
        f"2026-01-01T00:01:00.0000000Z ##[group]Suite: {suite} "
        f"(packages/{suite}/tests) — sharded (ran concurrently)",
    ]
    for tests, seconds in shard_lines:
        lines.append(
            f"2026-01-01T00:02:00.0000000Z Ran {tests} tests "
            f"in {seconds}s")
        lines.append("2026-01-01T00:02:00.1000000Z OK")
    lines.append("2026-01-01T00:03:00.0000000Z ##[endgroup]")
    return "\n".join(lines)


def _board_log_with_membership(shards, suite: str = "pkg") -> str:
    """A board log whose sharded group carries a membership
    line before each shard's Ran line (issue #2520): shards
    are (modules, tests, seconds) triples in shard order."""
    lines = [
        f"2026-01-01T00:01:00.0000000Z ##[group]Suite: {suite} "
        f"(packages/{suite}/tests) — sharded (ran concurrently)",
    ]
    total = len(shards)
    for idx, (modules, tests, seconds) in enumerate(shards):
        lines.append(
            "2026-01-01T00:01:30.0000000Z "
            f"Shard modules {idx + 1}/{total}: {' '.join(modules)}")
        lines.append(
            f"2026-01-01T00:02:00.0000000Z Ran {tests} tests "
            f"in {seconds}s")
        lines.append("2026-01-01T00:02:00.1000000Z OK")
    lines.append("2026-01-01T00:03:00.0000000Z ##[endgroup]")
    return "\n".join(lines)


def _board_log_with_seconds(shards, suite: str = "pkg") -> str:
    """A board log whose sharded group carries, after each
    shard's Ran line, that shard's module seconds lines
    (issue #2539): shards are (modules, tests, seconds,
    module_seconds) quadruples in shard order, the seconds
    lines in the timing child's sorted order."""
    lines = [
        f"2026-01-01T00:01:00.0000000Z ##[group]Suite: {suite} "
        f"(packages/{suite}/tests) — sharded (ran concurrently)",
    ]
    total = len(shards)
    for idx, (modules, tests, seconds, module_seconds) in enumerate(shards):
        lines.append(
            "2026-01-01T00:01:30.0000000Z "
            f"Shard modules {idx + 1}/{total}: {' '.join(modules)}")
        lines.append(
            f"2026-01-01T00:02:00.0000000Z Ran {tests} tests "
            f"in {seconds}s")
        lines.append("2026-01-01T00:02:00.1000000Z OK")
        for module in sorted(module_seconds):
            lines.append(
                "2026-01-01T00:02:00.2000000Z "
                f"Shard module seconds: {module} "
                f"{module_seconds[module]}")
    lines.append("2026-01-01T00:03:00.0000000Z ##[endgroup]")
    return "\n".join(lines)


class BoardEmitTests(unittest.TestCase):
    """The board re-earn (issue #2130): the deal reproduced
    from the committed table — test_one (50) alone in shard 1,
    test_two (30) + test_three (20) dealt 50 in shard 2 — and
    each shard's files rescaled by the board's own ratios."""

    def _fixture(self, tmp: str) -> Path:
        root = _package(tmp, shards=2, seconds=100)
        for name in ("test_one", "test_two", "test_three"):
            _write(root, f"tests/{name}.py", PASSING)
        _write(root, "shard-weights.json", json.dumps({
            "weights": {"test_one": 50.0, "test_two": 30.0,
                        "test_three": 20.0}}))
        return root

    def test_board_shard_lines_reads_only_the_suites_group(self):
        log = _board_log([(5, 25.0), (9, 150.0)])
        self.assertEqual(board_shard_lines(log, "pkg"),
                         [(5, 25.0), (9, 150.0)])
        self.assertEqual(board_shard_lines(log, "other"), [])

    def test_emit_from_board_rescales_each_shard_by_its_ratio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log([(5, 25.0), (9, 150.0)]))])
            self.assertEqual(weights, {
                "test_one": 25.0, "test_two": 90.0,
                "test_three": 60.0})
            self.assertEqual(load_weights(out), weights)
            table = json.loads(out.read_text(encoding="utf-8"))
            self.assertIn("run-a", table["source"])
            self.assertEqual(table["board_suite_seconds"], 175.0)

    def test_emit_from_board_averages_ratios_geometrically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log([(5, 25.0), (9, 150.0)])),
                 ("run-b", _board_log([(5, 100.0), (9, 50.0)]))])
            # Shard 1's ratios 0.5 and 2.0 cancel; shard 2's
            # 3.0 and 1.0 average to sqrt(3).
            self.assertEqual(weights["test_one"], 50.0)
            self.assertEqual(weights["test_two"], 52.0)
            self.assertEqual(weights["test_three"], 34.6)

    def test_emit_from_board_refuses_a_log_off_the_deal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            with self.assertRaises(ValueError):
                emit_weights_from_board(
                    str(root / "tests"), out,
                    [("run-a", _board_log([(5, 25.0)]))])

    def test_emit_from_board_refuses_logs_off_one_deal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            with self.assertRaises(ValueError):
                emit_weights_from_board(
                    str(root / "tests"), out,
                    [("run-a", _board_log([(5, 25.0), (9, 150.0)])),
                     ("run-b", _board_log([(6, 25.0), (8, 150.0)]))])

    def test_emit_from_board_requires_a_declaration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _package(tmp, shards=None)
            _write(root, "tests/test_one.py", PASSING)
            with self.assertRaises(ValueError):
                emit_weights_from_board(
                    str(root / "tests"), root / "shard-weights.json",
                    [("run-a", _board_log([(5, 25.0)]))])

    def test_emit_from_board_reads_the_root_suites_group(self):
        # Issue #2202: the root suite's board group is named
        # "root" with the bare tests dir — the re-earn finds
        # it by the suite label, not by the checkout's name.
        with tempfile.TemporaryDirectory() as tmp:
            root = _tree(tmp, shards=2, seconds=100)
            for name in ("test_one", "test_two", "test_three"):
                _write(root, f"tests/{name}.py", PASSING)
            out = root / "shard-weights.json"
            _write(root, "shard-weights.json", json.dumps({
                "weights": {"test_one": 50.0, "test_two": 30.0,
                            "test_three": 20.0}}))
            lines = [
                "2026-01-01T00:01:00.0000000Z ##[group]Suite: root "
                "(tests) — sharded (ran concurrently)",
                "2026-01-01T00:02:00.0000000Z Ran 5 tests in 25.0s",
                "2026-01-01T00:02:00.1000000Z OK",
                "2026-01-01T00:02:30.0000000Z Ran 9 tests in 150.0s",
                "2026-01-01T00:02:30.1000000Z OK",
                "2026-01-01T00:03:00.0000000Z ##[endgroup]",
            ]
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", "\n".join(lines))])
            self.assertEqual(weights, {
                "test_one": 25.0, "test_two": 90.0,
                "test_three": 60.0})
            table = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(table["suite"], "root")


    def test_board_shard_membership_reads_the_group(self):
        log = _board_log_with_membership([
            (["test_two"], 9, 150.0),
            (["test_one", "test_three"], 5, 25.0),
        ])
        self.assertEqual(
            board_shard_membership(log, "pkg"),
            [["test_two"], ["test_one", "test_three"]])
        # A group printed before the lines stood reads as
        # no membership, and a group whose lines do not
        # number themselves in order does too.
        self.assertEqual(
            board_shard_membership(
                _board_log([(5, 25.0), (9, 150.0)]), "pkg"),
            [])
        shuffled = _board_log_with_membership([
            (["test_two"], 9, 150.0),
            (["test_one", "test_three"], 5, 25.0),
        ]).replace("Shard modules 1/2", "Shard modules 2/2")
        self.assertEqual(board_shard_membership(shuffled, "pkg"), [])

    def test_emit_from_board_prices_modules_by_their_piles(self):
        # Issue #2520: the fed log's deal is not the committed
        # table's deal — test_two sat alone in the hot shard,
        # test_one and test_three together in the cold one.
        # The prices follow the modules: test_two takes its
        # own pile's ratio (150 / 30), the pair take theirs
        # (25 / 70) — where the position form would have
        # priced test_one at the first shard's ratio and the
        # pair at the second's.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_membership([
                    (["test_two"], 9, 150.0),
                    (["test_one", "test_three"], 5, 25.0),
                ]))])
            self.assertEqual(weights, {
                "test_one": 17.9, "test_two": 150.0,
                "test_three": 7.1})
            table = json.loads(out.read_text(encoding="utf-8"))
            self.assertIn("shard membership", table["source"])
            self.assertIn("run-a", table["source"])
            self.assertEqual(table["board_suite_seconds"], 175.0)

    def test_emit_from_board_averages_membership_ratios(self):
        # A module that sat in different piles across the fed
        # logs takes the geometric mean of its piles' ratios.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_membership([
                    (["test_two"], 9, 150.0),
                    (["test_one", "test_three"], 5, 25.0),
                ])),
                 ("run-b", _board_log_with_membership([
                     (["test_two"], 9, 30.0),
                     (["test_one", "test_three"], 5, 140.0),
                 ]))])
            # test_two: sqrt(5.0 * 1.0); the pair:
            # sqrt((25/70) * 2.0).
            self.assertEqual(weights, {
                "test_one": 42.3, "test_two": 67.1,
                "test_three": 16.9})

    def test_emit_from_board_mixed_logs_price_from_membership(self):
        # A fed log without the lines stands aside for the
        # membership form — the prices are the membership
        # log's alone, and the provenance names only it.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_membership([
                    (["test_two"], 9, 150.0),
                    (["test_one", "test_three"], 5, 25.0),
                ])),
                 ("run-b", _board_log([(5, 25.0), (9, 150.0)]))])
            self.assertEqual(weights, {
                "test_one": 17.9, "test_two": 150.0,
                "test_three": 7.1})
            table = json.loads(out.read_text(encoding="utf-8"))
            self.assertNotIn("run-b", table["source"])

    def test_emit_from_board_membership_off_corpus_stands_aside(self):
        # A membership that omits a standing module ran
        # another corpus: it stands aside for the membership
        # form, and the position form prices the log whole,
        # as before.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_membership([
                    (["test_one"], 5, 25.0),
                    (["test_two"], 9, 150.0),
                ]))])
            self.assertEqual(weights, {
                "test_one": 25.0, "test_two": 90.0,
                "test_three": 60.0})
            table = json.loads(out.read_text(encoding="utf-8"))
            self.assertNotIn("shard membership", table["source"])

    def test_board_shard_module_seconds_reads_the_group(self):
        log = _board_log_with_seconds([
            (["test_two"], 9, 150.0, {"test_two": 10.0}),
            (["test_one", "test_three"], 5, 25.0,
             {"test_one": 60.0, "test_three": 30.0}),
        ])
        self.assertEqual(
            board_shard_module_seconds(log, "pkg"),
            [{"test_two": 10.0},
             {"test_one": 60.0, "test_three": 30.0}])
        self.assertEqual(
            board_shard_module_seconds(log, "other"), [])
        # A group whose seconds lines stand in only one
        # shard's segment is a partial record: no record
        # for this form.
        partial = _board_log_with_seconds([
            (["test_two"], 9, 150.0, {"test_two": 10.0}),
            (["test_one", "test_three"], 5, 25.0, {}),
        ])
        self.assertEqual(board_shard_module_seconds(partial, "pkg"), [])

    def test_emit_from_board_prices_modules_by_their_own_seconds(self):
        # Issue #2539: test_two's pile ran 150s, but its own
        # seconds are 10 — the seconds form prices the
        # module, not the pile (the membership form on the
        # same log prices test_two at 150.0). The member
        # seconds total the dealt total (100), so the
        # normalization is 1 and the prices are the seconds
        # themselves.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_seconds([
                    (["test_two"], 9, 150.0, {"test_two": 10.0}),
                    (["test_one", "test_three"], 5, 25.0,
                     {"test_one": 60.0, "test_three": 30.0}),
                ]))])
            self.assertEqual(weights, {
                "test_one": 60.0, "test_two": 10.0,
                "test_three": 30.0})
            table = json.loads(out.read_text(encoding="utf-8"))
            self.assertIn("module seconds", table["source"])
            self.assertIn("run-a", table["source"])
            self.assertEqual(table["board_suite_seconds"], 100.0)

    def test_emit_from_board_seconds_normalize_to_the_tables_total(self):
        # The log's mass is twice the table's: every price
        # is the module's seconds at the table's scale.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_seconds([
                    (["test_two"], 9, 300.0, {"test_two": 20.0}),
                    (["test_one", "test_three"], 5, 50.0,
                     {"test_one": 120.0, "test_three": 60.0}),
                ]))])
            self.assertEqual(weights, {
                "test_one": 60.0, "test_two": 10.0,
                "test_three": 30.0})

    def test_emit_from_board_seconds_average_geometrically(self):
        # A module priced from two logs takes the geometric
        # mean of its normalized seconds in each.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_seconds([
                    (["test_two"], 9, 150.0, {"test_two": 10.0}),
                    (["test_one", "test_three"], 5, 25.0,
                     {"test_one": 60.0, "test_three": 30.0}),
                ])),
                 ("run-b", _board_log_with_seconds([
                     (["test_two"], 9, 90.0, {"test_two": 30.0}),
                     (["test_one", "test_three"], 5, 40.0,
                      {"test_one": 20.0, "test_three": 10.0}),
                 ]))])
            # Run-b's member seconds total 60 against the
            # dealt 100: test_two sqrt(10 * 50), test_one
            # sqrt(60 * 100/3), test_three sqrt(30 * 50/3).
            self.assertEqual(weights, {
                "test_one": 44.7, "test_two": 22.4,
                "test_three": 22.4})

    def test_emit_from_board_seconds_outsider_line_unpriced(self):
        # A seconds line naming a module outside the shard's
        # membership stands in the record unpriced, and a
        # member the lines never name keeps its prior price.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_seconds([
                    (["test_two"], 9, 150.0,
                     {"test_two": 10.0, "test_outside": 500.0}),
                    (["test_one", "test_three"], 5, 25.0,
                     {"test_one": 60.0}),
                ]))])
            # The priced seconds total 70 against the dealt
            # 100; test_three stands at its prior 20.0.
            self.assertEqual(weights, {
                "test_one": 85.7, "test_two": 14.3,
                "test_three": 20.0})

    def test_emit_from_board_partial_seconds_price_from_membership(self):
        # Seconds lines in one shard's segment only: the
        # seconds form stands aside and the membership form
        # prices the log, exactly as a log printed before
        # the lines stood.
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fixture(tmp)
            out = root / "shard-weights.json"
            weights = emit_weights_from_board(
                str(root / "tests"), out,
                [("run-a", _board_log_with_seconds([
                    (["test_two"], 9, 150.0, {"test_two": 10.0}),
                    (["test_one", "test_three"], 5, 25.0, {}),
                ]))])
            self.assertEqual(weights, {
                "test_one": 17.9, "test_two": 150.0,
                "test_three": 7.1})
            table = json.loads(out.read_text(encoding="utf-8"))
            self.assertIn("shard membership", table["source"])


if __name__ == "__main__":
    unittest.main()
