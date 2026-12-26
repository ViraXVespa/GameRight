from benchmarkrecordkit import *  # noqa: F401,F403
from benchmarkrecordkit import BenchmarkRecordFixture
from benchmarkrecordkit import _evidence_json, _load_record, _run_argv, _setup_argv  # noqa: F401

class BenchmarkRecordBootTests(BenchmarkRecordFixture):

    def test_boot_summary_names_attach_mechanism(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "verified", run=run,
                                      mechanism="catalog-dispatch"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("MCP attach mechanisms", text)
        self.assertIn("with-boot catalog-dispatch", text)

    def test_boot_battery_rows_accepted(self):
        self.assertEqual(
            self._add(self._boot_argv("without", "absent", "absent")), 0)
        self.assertEqual(
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable")), 0)
        rows = self._rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["battery"], "boot-context")
        self.assertEqual(rows[1]["arm"], "with-boot")

    def test_boot_arm_without_battery_refused(self):
        with self.assertRaises(SystemExit):
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", battery=False))
        self.assertEqual(self._rows(), [])

    def test_battery_on_job_arm_refused(self):
        with self.assertRaises(SystemExit):
            self._add(self._boot_argv("with-simple", "present",
                                      "verified"))
        self.assertEqual(self._rows(), [])

    def test_boot_summary_renders_per_run_and_direction(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("## attrs-boot", text)
        self.assertIn("Boot-context battery", text)
        self.assertIn("| with-boot † | 1 |", text)
        # Equal medians here (identical fixture numbers) — the
        # direction line states it plainly rather than spinning.
        self.assertIn("the two medians are equal", text)

    def test_boot_summary_medians_never_blend_versions(self):
        # with-boot measured at two versions — three runs at 0.1.1
        # (total 800 each) and three at 0.1.6 (total 500 each): the
        # median table and the direction verdict use the 0.1.6 group
        # alone, the 0.1.1 group renders as its own historical line,
        # and the blended median (650) appears nowhere.
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run, input_tokens=1000,
                                      output_tokens=100))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run,
                                      version="0.1.1",
                                      input_tokens=700,
                                      output_tokens=100))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run,
                                      version="0.1.6",
                                      input_tokens=400,
                                      output_tokens=100))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-boot | 3 | 3 | 500 | 400 | 100 |", text)
        self.assertNotIn("| with-boot | 6 |", text)
        self.assertIn(
            "- GameRight 0.1.1 — with-boot: 3 runs, 3 succeeded; "
            "median total 800 (input 700 · output 100)", text)
        self.assertIn(
            "the with-boot median is 600 tokens LOWER than without",
            text)
        self.assertNotIn("650", text)

    def test_boot_summary_single_version_unlabelled(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-boot | 3 | 3 | 110 | 100 | 10 |", text)
        self.assertNotIn("historical record", text)
        self.assertNotIn("grouped per GameRight version", text)
