"""The heavy-job queue (issue #1083): the general form of
the capped local queue for agent seats, standing in
tools/heavy-queue.py as the conversion family's standalone
tools stand.

The proof the issue names, over scratch job commands and a
scratch queue home:

- two suite-class jobs submitted together under cap 1:
  the queue's own status reads the first running with its
  class and an age while the second waits first in line,
  and the records afterwards prove the second started
  only after the first finished;
- with enforcement toggled off in the settings file, a
  further heavy job runs without queuing (its record
  stamps the unqueued mode) and the status read shows
  the off state on its face; the commissioned defaults
  restore and read back;
- an unknown class refuses at submit, naming the bad
  value;
- a settings file that cannot be read, or carries insane
  values, reads UNKNOWN on the status face and refuses
  submits;
- a running record whose process is gone is named
  orphaned on its record by the runner's next cycle,
  never left holding a cap slot silently;
- wait carries the job's own outcome: 0 on success, the
  job's own exit code on failure, 2 for an unknown job.

Every act drives the tool as a separate process against
the scratch home — the cross-seat form the queue exists
for — so the records the assertions read are the ones
concurrent seats would read.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "heavy-queue.py"


def _load():
    spec = importlib.util.spec_from_file_location("heavy_queue", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _poll(predicate, timeout=30.0, interval=0.25):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


class HeavyQueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "queue-home"

    def tearDown(self):
        self.tmp.cleanup()

    # -- the tool, driven as its own process --------------------

    def cli(self, *args, expect=None):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--home", str(self.home),
             *[str(a) for a in args]],
            capture_output=True, text=True, timeout=120,
        )
        if expect is not None:
            self.assertEqual(proc.returncode, expect,
                             f"{args}: {proc.stdout}\n{proc.stderr}")
        return proc

    def submit(self, job_class, title, command, door="test-door"):
        proc = self.cli("submit", "--by", "test-seat", "--door", door,
                        "--class", job_class, "--title", title,
                        "--command", command, expect=0)
        return proc.stdout.strip()

    def record(self, job_id):
        path = self.home / "jobs" / f"{job_id}.json"
        return json.loads(path.read_text())

    def status_text(self):
        return self.cli("status", expect=0).stdout

    # -- the done-proof ------------------------------------------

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
        job = self.submit("release-check", "unqueued check", "true")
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

    # -- the refusals ---------------------------------------------

    def test_unknown_class_refused_naming_the_value(self):
        proc = self.cli("submit", "--by", "test-seat", "--door", "d",
                        "--class", "bogus-class", "--title", "nope",
                        "--command", "true", expect=2)
        self.assertIn("bogus-class", proc.stderr)
        self.assertIn("unknown class", proc.stderr)

    def test_unreadable_settings_read_unknown_and_refuse(self):
        self.home.mkdir(parents=True)
        settings = self.home / "heavy-queue-settings.json"
        settings.write_text("{not json")
        self.assertIn("settings UNKNOWN", self.status_text())
        proc = self.cli("submit", "--by", "test-seat", "--door", "d",
                        "--class", "suite", "--title", "nope",
                        "--command", "true", expect=2)
        self.assertIn("UNKNOWN", proc.stderr)

    def test_insane_settings_read_unknown(self):
        self.home.mkdir(parents=True)
        settings = self.home / "heavy-queue-settings.json"
        settings.write_text(json.dumps({"enforcement": "on", "cap": 0}))
        self.assertIn("settings UNKNOWN", self.status_text())

    # -- orphans and wait outcomes --------------------------------

    def test_orphaned_running_record_is_named(self):
        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        dead_pid = proc.pid
        proc.wait()
        planted = {
            "id": "20000101-000000-planted-orphan",
            "title": "planted orphan",
            "submitted_by": "test-seat",
            "door": "test-door",
            "job_class": "suite",
            "command": "sleep 600",
            "cwd": self.tmp.name,
            "created_at": "2000-01-01T00:00:00+00:00",
            "status": "running",
            "enforcement_at_submit": "on",
            "cap_at_submit": 1,
            "settings_source": "planted",
            "mode": "queued",
            "started_at": "2000-01-01T00:00:00+00:00",
            "runner_pid": dead_pid,
            "runner_stamp": 1,
        }
        jobs = self.home / "jobs"
        jobs.mkdir(parents=True)
        (jobs / f"{planted['id']}.json").write_text(json.dumps(planted))
        # A fresh submit wakes the runner; its cycle names the orphan.
        quick = self.submit("suite", "quick job", "true")
        self.cli("wait", quick, expect=0)

        def orphan_named():
            rec = self.record(planted["id"])
            return rec["status"] == "failed" and rec.get("orphan") is True

        self.assertTrue(_poll(orphan_named, timeout=20),
                        "the runner never named the planted orphan")

    def test_wait_carries_the_jobs_own_exit_code(self):
        job = self.submit("suite", "failing job", "exit 3")
        proc = self.cli("wait", job)
        self.assertEqual(proc.returncode, 3)

    def test_wait_on_unknown_job_is_2(self):
        proc = self.cli("wait", "no-such-job")
        self.assertEqual(proc.returncode, 2)


class HomeResolutionTests(unittest.TestCase):
    def test_home_precedence(self):
        module = _load()
        with tempfile.TemporaryDirectory() as tmp:
            explicit = Path(tmp) / "explicit"
            env_home = Path(tmp) / "from-env"
            old = os.environ.get(module.ENV_HOME)
            os.environ[module.ENV_HOME] = str(env_home)
            try:
                self.assertEqual(module.resolve_home(str(explicit)),
                                 explicit)
                self.assertEqual(module.resolve_home(), env_home)
            finally:
                if old is None:
                    os.environ.pop(module.ENV_HOME, None)
                else:
                    os.environ[module.ENV_HOME] = old
            self.assertEqual(
                module.resolve_home(),
                Path.home() / ".gameright" / "heavy-queue")


if __name__ == "__main__":
    unittest.main()
