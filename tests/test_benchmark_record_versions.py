from benchmarkrecordkit import *  # noqa: F401,F403
from benchmarkrecordkit import BenchmarkRecordFixture
from benchmarkrecordkit import _evidence_json, _load_record, _run_argv, _setup_argv  # noqa: F401

class BenchmarkRecordVersionsTests(BenchmarkRecordFixture):
    def test_summary_job_medians_never_blend_versions(self):
        # with-full measured at two versions — three runs at 0.1.1
        # (total 800 each) and three at 0.1.6 (total 500 each): the
        # headline row is the 0.1.6 group alone, the 0.1.1 group
        # renders as its own labelled historical line, the blended
        # median (650) appears nowhere, and savings are computed
        # from the headline median, not the blend.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run,
                                input_tokens=1000, output_tokens=100))
            self._add(_run_argv("with-full", "present", "verified",
                                run=run, version="0.1.1",
                                input_tokens=700, output_tokens=100))
            self._add(_run_argv("with-full", "present", "verified",
                                run=run, version="0.1.6",
                                input_tokens=400, output_tokens=100))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-full | 3 | 3 | 500 | 400 | 100 |", text)
        self.assertNotIn("| with-full | 6 |", text)
        self.assertIn("with-full: GameRight 0.1.6", text)
        self.assertIn(
            "- GameRight 0.1.1 — with-full: 3 runs, 3 succeeded; "
            "median total 800 (input 700 · output 100)", text)
        self.assertIn("| full | 600 | — (no setup measured) |", text)
        self.assertNotIn("650", text)

    def test_summary_job_medians_single_version_unlabelled(self):
        # Each arm measured at exactly one version (different
        # versions per arm is the record's reality, not blending):
        # the render is the plain table, no grouping lines at all.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run))
            self._add(_run_argv("with-full", "present", "verified",
                                run=run, version="0.1.6"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-full | 3 | 3 | 110 | 100 | 10 |", text)
        self.assertNotIn("historical record", text)
        self.assertNotIn("grouped per GameRight version", text)

    def test_summary_setup_medians_never_blend_versions(self):
        # One stale session at 0.1.1 and three at 0.1.6: the current
        # line is the median over the 0.1.6 sessions alone, the 0.1.1
        # session renders as its own labelled historical line, and
        # the blended median (2,500) appears nowhere.
        self._add(_setup_argv("simple", 1000, 200, version="0.1.1"))
        for ins, outs in ((1900, 100), (2900, 100), (3900, 100)):
            self._add(_setup_argv("simple", ins, outs, version="0.1.6"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn(
            "GameRight 0.1.6 (current): simple: 3,000 "
            "(input 2,900 · output 100)", text)
        self.assertIn(
            "GameRight 0.1.1 (historical record): simple: 1,200 "
            "(input 1,000 · output 200)", text)
        self.assertIn(
            "Setup sessions per tier: simple — 3 at GameRight 0.1.6, "
            "1 at GameRight 0.1.1", text)
        self.assertNotIn("simple: 2,500", text)
