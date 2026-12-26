from heavyqueuekit import *  # noqa: F401,F403
from heavyqueuekit import HeavyQueueFixture
from heavyqueuekit import _load, _poll  # noqa: F401

class HeavyQueueSerialTests(HeavyQueueFixture):
    def test_two_jobs_serialize_under_cap_one(self):
        first = self.submit("suite", "first suite", "sleep 4")
        second = self.submit("suite", "second suite", "sleep 1")

        def first_running_second_waiting():
            text = self.status_text()
            return (f"running: {first}" in text and "[suite]" in text
                    and "— age" in text
                    and f"1. {second}" in text)

        self.assertTrue(
            _poll(first_running_second_waiting),
            f"status never showed the serialized pair:\n"
            f"{self.status_text()}")
        self.cli("wait", first, expect=0)
        self.cli("wait", second, expect=0)
        one, two = self.record(first), self.record(second)
        self.assertEqual(one["status"], "done")
        self.assertEqual(two["status"], "done")
        self.assertGreaterEqual(
            datetime.fromisoformat(two["started_at"]),
            datetime.fromisoformat(one["finished_at"]),
        )
        # The setting was stamped once at submit, not re-derived.
        self.assertEqual(one["enforcement_at_submit"], "on")
        self.assertEqual(one["cap_at_submit"], 1)
        self.assertEqual(one["mode"], "queued")

    def test_enforcement_off_runs_at_once_and_reads_back(self):
        self.cli("settings", "--enforcement", "off", expect=0)
        self.assertIn("enforcement OFF", self.status_text())
        job = self.submit("release-check", "unqueued check", "exit 0")
        self.cli("wait", job, expect=0)
        rec = self.record(job)
        self.assertEqual(rec["mode"], "unqueued")
        self.assertEqual(rec["enforcement_at_submit"], "off")
        # The commissioned defaults restore and read back.
        out = self.cli("settings", "--enforcement", "on", "--cap", "1",
                       expect=0).stdout
        self.assertIn("enforcement: on", out)
        self.assertIn("cap: 1", out)
        self.assertIn("enforcement ON, cap 1", self.status_text())

    def test_defaults_stand_with_no_settings_file(self):
        self.assertIn("enforcement ON, cap 1", self.status_text())
        self.assertIn("commissioned defaults", self.status_text())

    def test_unknown_class_refused_naming_the_value(self):
        proc = self.cli("submit", "--by", "test-seat", "--door", "d",
                        "--class", "bogus-class", "--title", "nope",
                        "--command", "exit 0", expect=2)
        self.assertIn("bogus-class", proc.stderr)
        self.assertIn("unknown class", proc.stderr)

    def test_unreadable_settings_read_unknown_and_refuse(self):
        self.home.mkdir(parents=True)
        settings = self.home / "heavy-queue-settings.json"
        settings.write_text("{not json")
        self.assertIn("settings UNKNOWN", self.status_text())
        proc = self.cli("submit", "--by", "test-seat", "--door", "d",
                        "--class", "suite", "--title", "nope",
                        "--command", "exit 0", expect=2)
        self.assertIn("UNKNOWN", proc.stderr)

    def test_insane_settings_read_unknown(self):
        self.home.mkdir(parents=True)
        settings = self.home / "heavy-queue-settings.json"
        settings.write_text(json.dumps({"enforcement": "on", "cap": 0}))
        self.assertIn("settings UNKNOWN", self.status_text())
