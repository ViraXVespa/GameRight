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
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.prove.conddeps import exercise_conditional_deps

from test_conddeps import make_tree, write


def make_wheel(argv) -> bool:
    """A `pip wheel` call's filesystem effect, minimally:
    the one wheel file the build would leave in its
    --wheel-dir, named for the folder it was built from.
    Returns True when the call was a wheel build."""
    if "wheel" not in argv:
        return False
    out_dir = Path(argv[argv.index("--wheel-dir") + 1])
    out_dir.mkdir(parents=True, exist_ok=True)
    folder = Path(argv[-1])
    (out_dir / f"{folder.name}.whl").write_text("", encoding="utf-8")
    return True


class StubRunner:
    """Records the commands; fails the legs named in `fail`."""

    def __init__(self, fail=()):
        self.calls: list[list[str]] = []
        self.fail = set(fail)

    def __call__(self, argv, cwd=None, env=None):
        self.calls.append(list(argv))
        joined = " ".join(argv)
        if make_wheel(argv):
            return 0, ""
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

    def wheel_builds(self) -> list[list[str]]:
        return [c for c in self.calls if "wheel" in c]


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
        # repo set installs the repo distribution as the wheel
        # the exercise built from its checkout folder —
        # neither installs a hand-kept list.
        self.assertTrue(any("wobble>=1" in c for c in flat), flat)
        self.assertTrue(any("beta.whl" in c for c in flat), flat)
        self.assertTrue(
            all("alpha.whl" in c for c in flat), flat
        )
        # Each distinct repo distribution is built into a
        # wheel once, from its project folder, however many
        # sets' closures name it (issue #2529).
        builds = [" ".join(c) for c in runner.wheel_builds()]
        self.assertEqual(len(builds), 2, builds)
        self.assertTrue(any("packages/alpha" in c for c in builds), builds)
        self.assertTrue(any("packages/beta" in c for c in builds), builds)
        text = "\n".join(found.lines)
        self.assertIn("all 2 declared set(s)", text)
        self.assertIn("set fixture-alpha[heavy]:", text)
        self.assertIn("set fixture-alpha[friend]:", text)

    def test_installs_do_not_compile_bytecode(self):
        # The venvs are thrown away with the exercise's temp
        # root (issue #2629): pip's compilation of the
        # installed tree is work no leg reads — the imports
        # leg compiles what it loads, in the same run — so
        # every set's install passes --no-compile. The wheel
        # builds are not installs and carry no such flag.
        runner = StubRunner()
        found = exercise_conditional_deps(self.root, runner=runner)
        self.assertEqual(found.status, "PASS", found.lines)
        installs = runner.installs()
        self.assertTrue(installs)
        for call in installs:
            self.assertIn("--no-compile", call)
        for call in runner.wheel_builds():
            self.assertNotIn("--no-compile", call)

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

    def test_the_record_stands_in_declaration_order(self):
        # The sets run concurrently (issue #2529); their line
        # blocks are assembled in declaration order, so the
        # exercise's record reads as the serial form's did.
        runner = StubRunner()
        found = exercise_conditional_deps(self.root, runner=runner)
        self.assertEqual(found.status, "PASS", found.lines)
        text = "\n".join(found.lines)
        heavy = text.index("set fixture-alpha[heavy]:")
        friend = text.index("set fixture-alpha[friend]:")
        self.assertLess(heavy, friend)


class ScopedExerciseTests(unittest.TestCase):
    """Issue #2844: the exercise scoped to the sets a run
    names — the CI tests job's form, where the provisioning
    derivation names the change's set alone. Unnamed, the
    exercise keeps its whole-corpus form (the tests above);
    a name no declaration carries fails in plain words."""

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

    def test_only_the_named_set_is_exercised(self):
        runner = StubRunner()
        found = exercise_conditional_deps(
            self.root, runner=runner, only=["fixture-alpha[heavy]"]
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["sets"], 1)
        self.assertEqual(len(runner.installs()), 1, runner.installs())
        text = "\n".join(found.lines)
        self.assertIn("the 1 set(s) this run names, of 2 declared", text)
        self.assertIn("set fixture-alpha[heavy]:", text)
        self.assertNotIn("set fixture-alpha[friend]:", text)

    def test_an_unknown_set_name_fails_in_plain_words(self):
        runner = StubRunner()
        found = exercise_conditional_deps(
            self.root, runner=runner, only=["fixture-alpha[nope]"]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unknown-sets")
        text = "\n".join(found.lines)
        self.assertIn("fixture-alpha[nope]", text)
        self.assertEqual(runner.installs(), [])


class OverlapRunner:
    """The first set's venv creation waits for the second
    set's to begin: the exercise can only pass if the sets
    run concurrently — under the serial form the wait
    expires and the first set's venv fails by name."""

    def __init__(self):
        self.friend_begun = threading.Event()

    def __call__(self, argv, cwd=None, env=None):
        if make_wheel(argv):
            return 0, ""
        joined = " ".join(argv)
        if "venv" in argv:
            if "fixture-alpha-heavy" in joined:
                if not self.friend_begun.wait(timeout=15):
                    return 1, "the friend set never began"
            elif "fixture-alpha-friend" in joined:
                self.friend_begun.set()
        return 0, ""


class ConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_the_sets_run_concurrently(self):
        runner = OverlapRunner()
        found = exercise_conditional_deps(self.root, runner=runner)
        self.assertEqual(found.status, "PASS", found.lines)


if __name__ == "__main__":
    unittest.main()
