from benchmarkrecordkit import *  # noqa: F401,F403
from benchmarkrecordkit import _evidence_json, _load_record, _run_argv, _setup_argv  # noqa: F401

RUNNER_PY = ROOT / "state" / "benchmarks" / "runner" / "runner.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("benchmark_runner",
                                                  RUNNER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BenchmarkRunnerWorkRootTests(unittest.TestCase):
    """The suite's work area is repo-defined (owner's architecture
    ruling, 2026-12-13): the default root is benchmarks/work/ under
    the repo root, derived from the runner's own location — never a
    home-directory folder. The env override still wins."""

    def setUp(self):
        self.runner = _load_runner()

    def test_default_work_root_is_under_the_repo_root(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            root = self.runner.default_work_root()
        self.assertEqual(root, ROOT / "state" / "benchmarks" / "work")

    def test_env_override_wins(self):
        with mock.patch.dict(os.environ,
                             {"GAMERIGHT_BENCH_WORK": "/somewhere/else"}):
            self.assertEqual(self.runner.default_work_root(),
                             Path("/somewhere/else"))


class BenchmarkRunnerPrepareTests(unittest.TestCase):
    """runner.py prepare reads the golden snapshot record: corrupt
    state refuses in the runner's plain `runner: FAIL` shape."""

    def setUp(self):
        self.runner = _load_runner()
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name)
        golden = (self.work / "open-rpg-guard" / "golden" / "simple")
        golden.mkdir(parents=True)
        (golden / "project.godot").write_text("", encoding="utf-8")
        self.record = (self.work / "open-rpg-guard" / "golden"
                       / "simple.json")

    def tearDown(self):
        self.tmp.cleanup()

    def _prepare(self) -> int:
        args = unittest.mock.Mock()
        args.subject = "open-rpg-guard"
        args.arm = "with-simple"
        args.dest = str(self.work / "dest")
        args.work_root = self.work
        with contextlib.redirect_stdout(io.StringIO()):
            return self.runner.cmd_prepare(args)

    def test_corrupt_snapshot_record_refused_plainly(self):
        self.record.write_text("not json {", encoding="utf-8")
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            args = unittest.mock.Mock()
            args.subject = "open-rpg-guard"
            args.arm = "with-simple"
            args.dest = str(self.work / "dest")
            args.work_root = self.work
            code = self.runner.cmd_prepare(args)
        self.assertEqual(code, 1)
        self.assertIn("runner: FAIL", stream.getvalue())
        self.assertIn("not readable JSON", stream.getvalue())

    def test_valid_snapshot_record_prepares(self):
        self.record.write_text('{"arena_path": "a/b.tscn"}',
                               encoding="utf-8")
        self.assertEqual(self._prepare(), 0)
        self.assertTrue((self.work / "dest" / "project.godot").is_file())

    def test_check_env_with_boot_is_a_cli_check(self):
        # with-boot is a legal arm. A missing CLI fails the check
        # (exit 1), it is not an argparse rejection (exit 2).
        with mock.patch.object(sys, "argv",
                               ["runner.py", "check-env", "--subject",
                                "attrs-boot", "--arm", "with-boot"]):
            with mock.patch.object(self.runner.shutil, "which",
                                   return_value=None):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = self.runner.main()
        self.assertEqual(code, 1)
        self.assertIn("with-boot", out.getvalue())
        self.assertIn("CLI not on PATH", out.getvalue())

    def test_clone_attrs_boot_is_a_known_subject(self):
        err = io.StringIO()
        with mock.patch.object(sys, "argv",
                               ["runner.py", "clone", "--subject",
                                "attrs-boot"]):
            with self.assertRaises(SystemExit) as caught:
                with contextlib.redirect_stderr(err):
                    self.runner.main()
        self.assertEqual(caught.exception.code, 2)
        self.assertNotIn("invalid choice", err.getvalue())
        self.assertIn("--dest", err.getvalue())

    def test_prepare_rejects_attrs_boot(self):
        err = io.StringIO()
        with mock.patch.object(sys, "argv",
                               ["runner.py", "prepare", "--subject",
                                "attrs-boot", "--arm", "without"]):
            with self.assertRaises(SystemExit) as caught:
                with contextlib.redirect_stderr(err):
                    self.runner.main()
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("invalid choice", err.getvalue())

    def test_attrs_boot_pin_is_the_full_sha(self):
        sha = self.runner.CLONE_SUBJECTS["attrs-boot"]["sha"]
        self.assertEqual(len(sha), 40)
        self.assertTrue(sha.startswith("024bf01"))
        self.assertNotIn("attrs-boot", self.runner.SUBJECTS)
