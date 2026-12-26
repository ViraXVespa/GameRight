from benchmarkrecordkit import *  # noqa: F401,F403
from benchmarkrecordkit import BenchmarkRecordFixture
from benchmarkrecordkit import _evidence_json, _load_record, _run_argv, _setup_argv  # noqa: F401

class BenchmarkRecordArmsTests(BenchmarkRecordFixture):
    def test_with_arm_unavailable_accepted(self):
        self.assertEqual(
            self._add(_run_argv("with-simple", "present", "unavailable")), 0)
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["env_mcp"], "unavailable")

    def test_with_arm_verified_accepted(self):
        self.assertEqual(
            self._add(_run_argv("with-full", "present", "verified")), 0)
        self.assertEqual(self._rows()[0]["env_mcp"], "verified")

    def test_verified_without_mechanism_refused(self):
        # A verified row names its attach mechanism — a claim of
        # verification with no mechanism named is not recorded.
        with self.assertRaises(SystemExit):
            self._add(_run_argv("with-full", "present", "verified",
                                mechanism=None))
        self.assertEqual(self._rows(), [])

    def test_mechanism_recorded_on_verified_row(self):
        self.assertEqual(
            self._add(_run_argv("with-full", "present", "verified",
                                mechanism="catalog-dispatch")), 0)
        row = self._rows()[0]
        self.assertEqual(row["env_mcp_mechanism"], "catalog-dispatch")

    def test_mechanism_with_unavailable_refused(self):
        # The mechanism names how a verified attach happened; an
        # unavailable row has no attach to name.
        argv = _run_argv("with-simple", "present", "unavailable")
        argv += ["--env-mcp-mechanism", "catalog-dispatch"]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_with_arm_absent_refused(self):
        with self.assertRaises(SystemExit):
            self._add(_run_argv("with-simple", "present", "absent"))
        self.assertEqual(self._rows(), [])

    def test_without_arm_unavailable_refused(self):
        with self.assertRaises(SystemExit):
            self._add(_run_argv("without", "absent", "unavailable"))
        self.assertEqual(self._rows(), [])

    def test_without_arm_absent_accepted(self):
        self.assertEqual(
            self._add(_run_argv("without", "absent", "absent")), 0)
        self.assertEqual(len(self._rows()), 1)

    def test_negative_token_counts_refused(self):
        for field in ("--input-tokens", "--output-tokens"):
            argv = _run_argv("without", "absent", "absent")
            argv[argv.index(field) + 1] = "-500"
            with self.assertRaises(SystemExit):
                self._add(argv)
        argv = _run_argv("without", "absent", "absent") + ["--total-tokens", "-1"]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_corrupt_results_line_refused_plainly(self):
        self._add(_run_argv("without", "absent", "absent"))
        with self.results.open("a", encoding="utf-8") as fh:
            fh.write("not json\n")
        with self.assertRaises(SystemExit):
            self._add(["render"])

    def test_non_object_results_line_refused_plainly(self):
        self.results.write_text("5\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self._add(["render"])
