"""affected-tests --run over a sharded suite (issue #2090).

The local selection runner consumes the same suiteshard
partition the board's aggregated step runs: a group whose
suite declares suite_shards is dealt into concurrent shards,
and the group's verdict is the deal's — every selected module
runs exactly once, a failing module failing the group. The
fixture tree's suite stands in a package that declares its
shards, with its weights table beside the declaration.
"""
from __future__ import annotations
from affectedrunkit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.prove.affectedrun import affected
from affectedrunkit import PASSING, write

DECLARATION = """\
test_roots: [packages/xcore/tests]
full_triggers: [pyproject.toml]
no_tests: [docs/, *.md]
"""

FAILING = (
    "import unittest\n\n"
    "class T(unittest.TestCase):\n"
    "    def test_planted(self):\n"
    "        self.assertEqual(5, 4)\n"
)


def make_sharded_tree(root: Path, failing: bool = False) -> Path:
    write(root, "design/affected.yaml", DECLARATION)
    write(root, "pyproject.toml", "")
    write(
        root, "packages/xcore/pyproject.toml",
        "[tool.gameright]\nsuite_seconds = 10\nsuite_shards = 2\n",
    )
    write(
        root, "packages/xcore/shard-weights.json",
        '{"weights": {"test_one": 1.0, "test_two": 1.0, '
        '"test_three": 1.0}}\n',
    )
    write(root, "packages/xcore/tests/test_one.py", PASSING)
    write(root, "packages/xcore/tests/test_two.py", PASSING)
    write(
        root, "packages/xcore/tests/test_three.py",
        FAILING if failing else PASSING,
    )
    return root


class ShardRunTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        # The shard children append their failure summaries to
        # the caller's collection file: keep the ambient one (the
        # board step's collected file, on CI) out of these
        # fixtures — a planted fixture failure must never stand
        # in a real run's collection.
        environ = {
            key: value
            for key, value in os.environ.items()
            if key not in ("GAMERIGHT_FAILURE_SUMMARY",
                           "GITHUB_STEP_SUMMARY")
        }
        environ["GAMERIGHT_FAILURE_SUMMARY"] = str(
            Path(self._tmp.name) / "collected.txt")
        patcher = mock.patch.dict(os.environ, environ, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_sharded_group_runs_every_module_once_and_passes(self):
        root = make_sharded_tree(Path(self._tmp.name))
        found = affected(root, files_arg="pyproject.toml", run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["run_exit"], 0)
        groups = found.fields["run_groups"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["suite"], "packages/xcore/tests")
        self.assertEqual(groups[0]["modules"], 3)
        self.assertEqual(groups[0]["exit"], 0)

    def test_a_failing_module_fails_the_sharded_group(self):
        root = make_sharded_tree(Path(self._tmp.name), failing=True)
        found = affected(root, files_arg="pyproject.toml", run=True)
        self.assertEqual(found.fields["run_exit"], 1)
        groups = found.fields["run_groups"]
        self.assertEqual(groups[0]["exit"], 1)


if __name__ == "__main__":
    unittest.main()
