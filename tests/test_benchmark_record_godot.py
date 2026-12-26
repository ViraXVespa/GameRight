from benchmarkrecordkit import *  # noqa: F401,F403
from benchmarkrecordkit import BenchmarkRecordFixture
from benchmarkrecordkit import _evidence_json, _load_record, _run_argv, _setup_argv  # noqa: F401

class BenchmarkRecordGodotTests(BenchmarkRecordFixture):
    def test_instrument_required_on_new_rows(self):
        argv = _run_argv("without", "absent", "absent")
        idx = argv.index("--instrument")
        del argv[idx:idx + 2]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_instrument_recorded_on_the_row(self):
        self.assertEqual(
            self._add(_run_argv("without", "absent", "absent",
                                instrument="grok-usage")), 0)
        self.assertEqual(self._rows()[0]["instrument"], "grok-usage")

    def test_env_godot_required_on_new_rows(self):
        # Every kind: a run row and a setup row without the
        # host's Godot version do not record (owner's ruling,
        # 2026-12-13 — the version is a recorded fact on the
        # row, so a row that cannot name it would pool runs
        # across engine builds the summary cannot tell apart).
        for argv in (_run_argv("without", "absent", "absent"),
                     _setup_argv("simple", 100, 10)):
            idx = argv.index("--env-godot")
            del argv[idx:idx + 2]
            with self.assertRaises(SystemExit):
                self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_env_godot_recorded_on_the_row(self):
        self.assertEqual(
            self._add(_run_argv(
                "without", "absent", "absent",
                godot="4.7.2.stable.steam.ed1daf0bf")), 0)
        self.assertEqual(self._rows()[0]["env_godot"],
                         "4.7.2.stable.steam.ed1daf0bf")
        self.assertEqual(
            self._add(_setup_argv("simple", 100, 10,
                                  godot="4.7.2.stable.official.abc1234")),
            0)
        self.assertEqual(self._rows()[1]["env_godot"],
                         "4.7.2.stable.official.abc1234")

    def test_summary_names_godot_versions(self):
        # Two arms recorded under two different host builds:
        # the summary names each arm's version apart — versions
        # are disclosed per row, never silently pooled.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run,
                                godot="4.7.2.stable.steam.ed1daf0bf"))
            self._add(_run_argv("with-simple", "present", "unavailable",
                                run=run,
                                godot="4.7.2.stable.official.abc1234"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn(
            "Godot versions (named per row, not pooled): "
            "without 4.7.2.stable.steam.ed1daf0bf, "
            "with-simple 4.7.2.stable.official.abc1234.", text)

    def test_boot_summary_names_godot_version(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn(
            "Godot versions (named per row, not pooled): "
            "without 4.7.2.stable.test, "
            "with-boot 4.7.2.stable.test.", text)

    def test_old_shape_row_renders_without_godot_clause(self):
        # A row recorded before the field existed: written to
        # the record directly, with no env_godot key. It renders
        # as it always did — the field's absence is a fact about
        # the row, and no clause is invented for it.
        row = {
            "kind": "run", "subject": "attrs-boot",
            "arm": "without", "battery": "boot-context", "run": 1,
            "prompt": "a", "agent_id": "agent-old", "model": "m",
            "input_tokens": 100, "output_tokens": 10,
            "total_tokens": 110, "tool_calls": 3, "turns": 2,
            "duration_seconds": None, "success": True,
            "gameright_version": "0.1.6", "prompt_sha256": "abc123",
            "env_cli": "absent", "env_mcp": "absent",
            "drift": "none", "date": "2026-12-09", "notes": "",
        }
        self.results.write_text(json.dumps(row, sort_keys=True) + "\n",
                                encoding="utf-8")
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| without | 1 | agent-ol | 100 | 10 | 110 "
                      "| yes |", text)
        self.assertNotIn("Godot versions", text)

    def test_summary_does_not_pool_two_instruments(self):
        # Same version, one arm, two counters: three runs at total
        # 100 and three at total 1,000. A pooled median would be 550.
        # The summary names both counters and does not print 550.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run,
                                input_tokens=90, output_tokens=10,
                                instrument="counter-a"))
            self._add(_run_argv("without", "absent", "absent", run=run,
                                input_tokens=900, output_tokens=100,
                                instrument="counter-b"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertNotIn("550", text)
        self.assertIn("counter-a", text)
        self.assertIn("counter-b", text)
        self.assertIn("token instruments are not pooled", text)
        self.assertIn("| without [counter-a] | 3 | 3 | 100 |", text)
        self.assertIn("| without [counter-b] | 3 | 3 | 1,000 |", text)

    def test_boot_summary_does_not_pool_two_instruments(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv(
                "without", "absent", "absent", run=run,
                input_tokens=90, output_tokens=10,
                instrument="counter-a"))
            self._add(self._boot_argv(
                "with-boot", "present", "unavailable", run=run,
                input_tokens=90, output_tokens=10,
                instrument="counter-a"))
            self._add(self._boot_argv(
                "with-boot", "present", "unavailable", run=run,
                input_tokens=900, output_tokens=100,
                instrument="counter-b"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertNotIn("550", text)
        self.assertIn("not pooled", text)
        self.assertNotIn("LOWER", text)
        self.assertNotIn("HIGHER", text)
        self.assertIn("| with-boot [counter-a] | 3 | 3 | 100 |", text)
        self.assertIn("| with-boot [counter-b] | 3 | 3 | 1,000 |", text)
