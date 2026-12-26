from benchmarkrecordkit import *  # noqa: F401,F403
from benchmarkrecordkit import BenchmarkRecordFixture
from benchmarkrecordkit import _evidence_json, _load_record, _run_argv, _setup_argv  # noqa: F401

class BenchmarkRecordEvidenceTests(BenchmarkRecordFixture):
    def test_verified_without_evidence_refused(self):
        # A verified claim with a mechanism but no evidence bundle
        # is the caller's word — the record cannot tell it from a
        # typed flag, so it is not recorded (issue #480).
        argv = _run_argv("with-full", "present", "verified")
        idx = argv.index("--env-mcp-evidence")
        del argv[idx:idx + 2]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_recorded_on_verified_row(self):
        self.assertEqual(
            self._add(_run_argv("with-full", "present", "verified",
                                mechanism="catalog-dispatch")), 0)
        evidence = self._rows()[0]["env_mcp_evidence"]
        self.assertEqual(evidence["server_command"], "gameright doc mcp")
        self.assertEqual(evidence["catalog_count"], 96)
        self.assertEqual(evidence["call_tool"],
                         "gameright_doc_changelog")
        self.assertEqual(evidence["surface_shape"], "flat")
        self.assertEqual(evidence["mechanism"], "catalog-dispatch")
        self.assertIn("call_result_sha256", evidence)

    def test_evidence_without_surface_shape_refused(self):
        # A new bundle names the surface shape it ran against
        # (#524): without it the row would pool across the flat
        # and restored eras. Rows already recorded predate the
        # field and stand; a new add does not.
        bundle = json.loads(_evidence_json())
        del bundle["surface_shape"]
        argv = _run_argv("with-full", "present", "verified",
                         mechanism="catalog-dispatch")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = json.dumps(bundle, sort_keys=True)
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_with_unavailable_refused(self):
        # The evidence evidences a verified attach; an unavailable
        # row has no attach to evidence.
        argv = _run_argv("with-simple", "present", "unavailable")
        argv += ["--env-mcp-evidence", _evidence_json()]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_mechanism_mismatch_refused(self):
        # The bundle and the row must name the same attach —
        # evidence produced under one mechanism cannot be recorded
        # under another's name.
        argv = _run_argv("with-full", "present", "verified",
                         mechanism="stdio direct attach")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = _evidence_json("catalog-dispatch")
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_malformed_evidence_refused(self):
        argv = _run_argv("with-full", "present", "verified")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = "not json"
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_without_round_trip_refused(self):
        # A bundle with a catalog but no dispatched call's result
        # evidences at most two of the bar's three legs.
        bundle = json.loads(_evidence_json())
        del bundle["call_result_sha256"]
        argv = _run_argv("with-full", "present", "verified")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = json.dumps(bundle, sort_keys=True)
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_summary_names_attach_mechanism(self):
        self._add(_run_argv("without", "absent", "absent", run=1))
        self._add(_run_argv("with-simple", "present", "verified",
                            run=1, mechanism="catalog-dispatch"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("MCP attach mechanisms", text)
        self.assertIn("with-simple catalog-dispatch", text)

    def test_summary_flags_unavailable_run(self):
        self._add(_run_argv("without", "absent", "absent", run=1))
        self._add(_run_argv("with-simple", "present", "unavailable", run=1))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        # Standing note in the header…
        self.assertIn("MCP-unavailable runs present", text)
        self.assertIn("measure the CLI surface only", text)
        self.assertIn("still owed", text)
        # …and the per-run flag.
        self.assertIn("- † with-simple run 1", text)
        self.assertIn("- † with-simple run 1 (GameRight 0.1.1)", text)

    def test_summary_quiet_without_unavailable_runs(self):
        self._add(_run_argv("with-simple", "present", "verified", run=1))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertNotIn("MCP-unavailable", text)

    def test_summary_reports_input_output_split(self):
        # The headline keeps the total; the input/output split rides
        # beside it — in the setup-cost line and in the per-arm rows,
        # over the same successful-run population as the total median.
        self._add(_setup_argv("simple", 1000, 200))
        self._add(_run_argv("without", "absent", "absent", run=1))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("simple: 1,200 (input 1,000 · output 200)", text)
        self.assertIn("Median input tokens (successful runs)", text)
        self.assertIn("Median output tokens (successful runs)", text)
        self.assertIn("| without | 1 | 1 | 110 | 100 | 10 |", text)
