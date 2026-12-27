"""Prove conditional-deps exercise tests (issue #2121): the
tests half of the ruling — each declared conditional set is
installed and loaded. The runner is stubbed: these tests
judge the exercise's composition (what it would install,
from where, and what it would load and run) and its verdict
form (a set's failure fails the run, by the set's name). The
live installs stand in the tests CI step the ruling adds.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.conddeps import exercise_conditional_deps

from test_conddeps import make_tree, write


class StubRunner:
    """Records the commands; fails the legs named in `fail`."""

    def __init__(self, fail=()):
        self.calls: list[list[str]] = []
        self.fail = set(fail)

    def __call__(self, argv, cwd=None, env=None):
        self.calls.append(list(argv))
        joined = " ".join(argv)
        if "venv" in argv and "venv" in self.fail:
            return 1, "venv refused"
        if "pip" in argv and "install" in argv and "install" in self.fail:
            return 1, "install refused"
        if "importlib" in joined and "probe" in self.fail:
            return 1, "probe refused"
        if "TestLoader" in joined and "suites" in self.fail:
            return 1, "suites refused"
        return 0, ""

    def installs(self) -> list[list[str]]:
        return [c for c in self.calls if "pip" in c and "install" in c]


class ExerciseTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))
        write(
            self.root,
            "packages/alpha/tests/test_engine.py",
            "import wobble\n",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def test_every_set_exercised_and_installs_composed(self):
        runner = StubRunner()
        found = exercise_conditional_deps(self.root, runner=runner)
        self.assertEqual(found.status, "PASS", found.lines)
        installs = runner.installs()
        self.assertEqual(len(installs), 2, installs)
        flat = [" ".join(c) for c in installs]
        # The third-party set installs its spec verbatim; the
        # repo set installs the repo distribution from the
        # checkout — neither installs a hand-kept list.
        self.assertTrue(any("wobble>=1" in c for c in flat), flat)
        self.assertTrue(any("packages/beta" in c for c in flat), flat)
        self.assertTrue(
            all("packages/alpha" in c for c in flat), flat
        )
        text = "\n".join(found.lines)
        self.assertIn("all 2 declared set(s)", text)
        self.assertIn("set fixture-alpha[heavy]:", text)
        self.assertIn("set fixture-alpha[friend]:", text)

    def test_a_failing_probe_fails_the_set_by_name(self):
        runner = StubRunner(fail={"probe"})
        found = exercise_conditional_deps(self.root, runner=runner)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("FAILED: fixture-alpha[heavy]: imports failed", text)

    def test_a_failing_install_fails_the_run(self):
        runner = StubRunner(fail={"install"})
        found = exercise_conditional_deps(self.root, runner=runner)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("install: FAIL", text)

    def test_a_failing_suite_fails_the_set(self):
        runner = StubRunner(fail={"suites"})
        found = exercise_conditional_deps(self.root, runner=runner)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("FAILED: fixture-alpha[heavy]: gated suites failed", text)


if __name__ == "__main__":
    unittest.main()
