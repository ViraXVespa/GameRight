from benchmarkrecordkit import *  # noqa: F401,F403
from benchmarkrecordkit import _evidence_json, _load_record, _run_argv, _setup_argv  # noqa: F401
from test_benchmark_record_prepare import _load_runner  # noqa: F401

def _gameright_script() -> str | None:
    """The tree's gameright CLI: beside the interpreter running
    the suite (the venv's console script) first, then on PATH.

    The order is load-bearing (#524's CI lesson): these tests
    judge the tree's own server, and an environment can carry a
    published install on PATH ahead of the tree's venv — the
    prove job's registry-divergence fallback is exactly that
    shape — where a PATH-first lookup would silently probe the
    published server and judge it in the tree's name."""
    sibling = Path(sys.executable).with_name("gameright")
    if sibling.is_file():
        return str(sibling)
    return shutil.which("gameright")


@unittest.skipUnless(_gameright_script(),
                     "needs the tree's gameright CLI installed")
class BenchmarkCheckEnvEvidenceTests(unittest.TestCase):
    """runner.py check-env produces the attach evidence for the
    with arms (issue #480): it probes the tree's own
    `gameright doc mcp` — attach, catalog, one dispatched call
    against the probe's scratch tree — and prints the bundle
    record.py accepts, instead of the manual assertion it used
    to print. A surface that will not attach produces no bundle
    and a plain failure."""

    def setUp(self):
        self.runner = _load_runner()
        self.probe = self.runner.mcpprobe
        self.script = _gameright_script()

    def _check_env(self, arm: str, mcp_server: str | None) -> tuple:
        # check-env verifies the topology (issue #568): the fixture
        # is a real run environment — a temp work root whose
        # run-env's bin carries the tree's CLI as its own console
        # script (a copy, as pip lays one down; a symlink would
        # resolve out of the environment, which is the failure the
        # topology check exists to name). The run declares the
        # tree's own version via --expected-version.
        import subprocess
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        work = Path(tmp.name)
        run_bin = work / "attrs-boot" / "run-env" / "bin"
        run_bin.mkdir(parents=True)
        cli = run_bin / "gameright"
        shutil.copy(self.script, cli)
        cli.chmod(cli.stat().st_mode | 0o111)
        version = self.runner.parse_version(
            subprocess.run([self.script, "--version"],
                           capture_output=True, text=True).stdout)
        args = mock.Mock()
        args.arm = arm
        args.subject = "attrs-boot"
        args.expected_version = version
        args.mcp_server = mcp_server
        args.work_root = work
        out = io.StringIO()
        with mock.patch.object(self.runner.shutil, "which",
                               return_value=str(cli)):
            with contextlib.redirect_stdout(out):
                code = self.runner.cmd_check_env(args)
        return code, out.getvalue()

    def test_probe_produces_the_evidence_bundle(self):
        bundle = self.probe.probe_mcp([self.script, "doc", "mcp"])
        self.assertEqual(bundle["server_name"], "gameright")
        self.assertTrue(bundle["server_version"])
        self.assertGreaterEqual(bundle["catalog_count"], 1)
        self.assertEqual(bundle["surface_shape"], "roots-actions")
        self.assertIn("gameright_doc", bundle["surface_roots"])
        self.assertEqual(bundle["call_tool"], "gameright_doc")
        self.assertEqual(bundle["call_op"], "changelog")
        self.assertEqual(bundle["call_arguments"],
                         {"op": "changelog", "action": "check"})
        self.assertTrue(
            bundle["call_result"].startswith("RESULT PASS"))
        self.assertEqual(len(bundle["call_result_sha256"]), 64)
        self.assertEqual(bundle["mechanism"], "stdio direct attach")

    def test_surface_derivation_reads_both_eras(self):
        # The shape is derived from the catalog, never asserted:
        # the flat catalog's one op-carrying tool (media clip's
        # own argument) must not misread the flat era as restored,
        # and the restored era is known by its server root.
        flat = [
            {"name": "gameright_doc_changelog",
             "inputSchema": {"properties": {}}},
            {"name": "gameright_media_clip",
             "inputSchema": {"properties": {"op": {"enum": ["info"]}}}},
        ]
        self.assertEqual(self.probe._surface(flat), ("flat", []))
        roots = [
            {"name": "gameright_doc",
             "inputSchema": {"properties": {"op": {"enum": ["changelog"]}}}},
            {"name": "gameright_server",
             "inputSchema": {"properties": {"op": {"enum": ["orient"]}}}},
        ]
        shape, names = self.probe._surface(roots)
        self.assertEqual(shape, "roots-actions")
        self.assertEqual(names, ["gameright_doc", "gameright_server"])

    def test_probe_failures_are_plain_words(self):
        with self.assertRaises(self.probe.ProbeError):
            self.probe.probe_mcp(["no-such-server-binary-xyz"])
        with self.assertRaises(self.probe.ProbeError):
            self.probe.probe_mcp([sys.executable, "-c", "pass"])

    def test_check_env_prints_recordable_evidence(self):
        code, text = self._check_env("with-simple", None)
        self.assertEqual(code, 0)
        line = next(ln for ln in text.splitlines()
                    if "MCP evidence JSON:" in ln)
        bundle = json.loads(line.split("MCP evidence JSON: ", 1)[1])
        self.assertEqual(bundle["mechanism"], "stdio direct attach")
        self.assertIn('--env-mcp-mechanism "stdio direct attach"',
                      text)
        # The recorder takes the bundle exactly as printed.
        record = _load_record()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        record.RESULTS = Path(tmp.name) / "results.jsonl"
        argv = _run_argv("with-simple", "present", "verified",
                         mechanism="stdio direct attach")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = json.dumps(bundle, sort_keys=True)
        with mock.patch.object(sys, "argv", ["record.py"] + argv):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(record.main(), 0)
        row = json.loads(record.RESULTS.read_text().splitlines()[0])
        self.assertEqual(row["env_mcp_evidence"]["catalog_count"],
                         bundle["catalog_count"])
        self.assertEqual(row["env_mcp_mechanism"],
                         "stdio direct attach")

    def test_check_env_unverifiable_server_fails_plainly(self):
        code, text = self._check_env(
            "with-full", "no-such-server-binary-xyz doc mcp")
        self.assertEqual(code, 1)
        self.assertIn("MCP surface NOT verified", text)
        self.assertNotIn("MCP verified", text)
        self.assertNotIn("MCP evidence JSON:", text)


if __name__ == "__main__":
    unittest.main()
