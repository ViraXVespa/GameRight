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
- a running record whose wrapper stands in state Z —
  dead and unreaped, its /proc stamp intact and
  matching — is named orphaned the same way, and the
  line behind it advances: the liveness read treats a
  zombie as not alive whatever its stamp says, while a
  live process under its own stamp still reads alive
  (issue #1410);
- wait carries the job's own outcome: 0 on success, the
  job's own exit code on failure, 2 for an unknown job;
- a suite submission that names no need is refused, and a
  job that names no worker is refused (issue #1508);
- a job waiting behind a tenant is cancelled, never
  started, when a pr.merged landing names its need, and
  the tenant is left running (issue #1508);
- a worker.finished landing stops that worker's running
  job and leaves another worker's job uncancelled;
- a wait that crosses the stated bound writes one signal
  into the journal and into the worker's hands while the
  job is still waiting.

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
        self._stop_home()
        self.tmp.cleanup()

    def _stop_home(self):
        pids = []
        pidfile = self.home / "runner.pid"
        if pidfile.exists():
            try:
                pids.append(int(pidfile.read_text().split()[0]))
            except (OSError, ValueError, IndexError):
                pass
        jobs = self.home / "jobs"
        if jobs.exists():
            for path in jobs.glob("*.json"):
                try:
                    rec = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                for key in ("runner_pid", "command_pid"):
                    if rec.get(key):
                        pids.append(int(rec[key]))
        for pid in pids:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    capture_output=True)
            else:
                try:
                    os.kill(pid, 15)
                except OSError:
                    pass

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

    def submit(self, job_class, title, command, door="test-door",
               worker="test-worker", need=None, desk=None):
        args = ["submit", "--by", "test-seat", "--worker", worker,
                "--door", door, "--class", job_class, "--title", title,
                "--command", command]
        if job_class == "suite" and need is None:
            need = "issue:test"
        if need is not None:
            args.extend(["--need", need])
        if desk is not None:
            args.extend(["--desk", desk])
        proc = self.cli(*args, expect=0)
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

    # -- the refusals ---------------------------------------------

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
        quick = self.submit("suite", "quick job", "exit 0")
        self.cli("wait", quick, expect=0)

        def orphan_named():
            rec = self.record(planted["id"])
            return rec["status"] == "failed" and rec.get("orphan") is True

        self.assertTrue(_poll(orphan_named, timeout=20),
                        "the runner never named the planted orphan")

    @unittest.skipUnless(
        sys.platform.startswith("linux") and hasattr(os, "fork"),
        "the zombie form is a Linux /proc specimen")
    def test_zombie_wrappers_record_reconciles_and_the_line_advances(self):
        zombie = os.fork()
        if zombie == 0:
            os._exit(0)
        try:
            def is_zombie():
                try:
                    with open(f"/proc/{zombie}/stat") as f:
                        return (f.read().rsplit(")", 1)[1]
                                .split()[0] == "Z")
                except OSError:
                    return False

            self.assertTrue(_poll(is_zombie, timeout=10),
                            "the specimen never stood in state Z")
            with open(f"/proc/{zombie}/stat") as f:
                stamp = int(f.read().rsplit(")", 1)[1].split()[19])
            planted = {
                "id": "20000101-000000-planted-zombie",
                "title": "planted zombie",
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
                "runner_pid": zombie,
                "runner_stamp": stamp,
            }
            jobs = self.home / "jobs"
            jobs.mkdir(parents=True)
            (jobs / f"{planted['id']}.json").write_text(
                json.dumps(planted))
            # The zombie's stamp matches its record, so only
            # the state read can free the slot: a fresh submit
            # wakes the runner, its cycle names the orphan,
            # and the waiting line advances past it.
            quick = self.submit("suite", "quick job", "exit 0")

            def orphan_named():
                rec = self.record(planted["id"])
                return (rec["status"] == "failed"
                        and rec.get("orphan") is True)

            self.assertTrue(
                _poll(orphan_named, timeout=20),
                "the runner never named the zombie's record orphaned")
            self.cli("wait", quick, expect=0)
            self.assertEqual(self.record(quick)["status"], "done")
        finally:
            os.waitpid(zombie, 0)

    def test_wait_carries_the_jobs_own_exit_code(self):
        job = self.submit("suite", "failing job", "exit 3")
        proc = self.cli("wait", job)
        self.assertEqual(proc.returncode, 3)

    def test_wait_on_unknown_job_is_2(self):
        proc = self.cli("wait", "no-such-job")
        self.assertEqual(proc.returncode, 2)

    # -- the tie and the signal (issue #1508) --------------------

    def _event(self, name, event):
        path = Path(self.tmp.name) / name
        path.write_text(json.dumps(event), encoding="utf-8")
        return path

    def test_a_suite_must_name_its_need_and_its_worker(self):
        missing_need = self.cli(
            "submit", "--by", "test-seat", "--worker", "w",
            "--door", "d", "--class", "suite", "--title", "unnamed",
            "--command", "exit 0", expect=2)
        self.assertIn("names its need", missing_need.stderr)
        missing_worker = self.cli(
            "submit", "--by", "test-seat", "--door", "d",
            "--class", "media", "--title", "unnamed",
            "--need", "issue:1", "--command", "exit 0", expect=2)
        self.assertIn("worker id", missing_worker.stderr)
        refused = self._event("opened.json", {
            "type": "pr.opened",
            "repo": "ViraXVespa/GameRight",
            "refs": {"pr": 1},
        })
        proc = self.cli("consume", "--event", str(refused), expect=2)
        self.assertIn("not a pr.merged", proc.stderr)

    def test_a_merged_need_cancels_the_job_waiting_behind_a_tenant(self):
        tenant = self.submit(
            "suite", "tenant suite", "sleep 5",
            worker="tenant-worker", need="ViraXVespa/GameRight#1")
        specimen = self.submit(
            "suite", "orphaned need", "sleep 30",
            worker="seat-worker", need="ViraXVespa/GameRight#1507")

        def queued():
            text = self.status_text()
            return (f"running: {tenant}" in text
                    and f"1. {specimen}" in text)

        self.assertTrue(_poll(queued), self.status_text())
        landing = self._event("merged.json", {
            "type": "pr.merged",
            "repo": "ViraXVespa/GameRight",
            "refs": {"pr": 1507},
        })
        out = self.cli("consume", "--event", str(landing), expect=0).stdout
        self.assertIn(specimen, out)
        self.assertNotIn(tenant, out)
        rec = self.record(specimen)
        self.assertEqual(rec["status"], "cancelled")
        self.assertNotIn("started_at", rec)
        self.assertIn(
            "need closed: ViraXVespa/GameRight#1507 merged",
            rec["cancel_cause"])
        self.assertEqual(self.record(tenant)["status"], "running")
        self.cli("wait", tenant, expect=0)
        # One runner cycle after the cap frees must not start it.
        time.sleep(2.5)
        later = self.record(specimen)
        self.assertEqual(later["status"], "cancelled")
        self.assertNotIn("started_at", later)
        self.assertEqual(self.cli("wait", specimen).returncode, 1)

    def test_a_dissolved_seat_stops_its_running_job_only(self):
        running = self.submit(
            "suite", "running suite", "sleep 40",
            worker="seat-4d3a610c", need="ViraXVespa/GameRight#1480")
        other = self.submit(
            "suite", "other suite", "sleep 1",
            worker="other-worker", need="ViraXVespa/GameRight#2")

        def is_running():
            return self.record(running).get("status") == "running"

        self.assertTrue(_poll(is_running), self.status_text())
        landing = self._event("finished.json", {
            "type": "worker.finished",
            "worker": "seat-4d3a610c",
            "refs": {"issue_ref": "ViraXVespa/GameRight#1480"},
        })
        self.cli("consume", "--event", str(landing), expect=0)
        rec = self.record(running)
        self.assertEqual(rec["status"], "cancelled")
        self.assertIn("started_at", rec)
        self.assertIn(
            "seat dissolved: worker seat-4d3a610c", rec["cancel_cause"])
        self.assertIn("need ViraXVespa/GameRight#1480", rec["cancel_cause"])
        self.assertNotEqual(self.record(other)["status"], "cancelled")
        # The stopped command's own exit must not rewrite the cause.
        time.sleep(1.5)
        self.assertEqual(self.record(running)["status"], "cancelled")

    def test_a_wait_past_the_bound_is_signaled_while_the_seat_stands(self):
        self.cli("settings", "--wait-bound", "1", expect=0)
        self.submit(
            "suite", "tenant suite", "sleep 8",
            worker="tenant-worker", need="issue:tenant")
        specimen = self.submit(
            "suite", "long wait", "sleep 30",
            worker="seat-worker", need="ViraXVespa/GameRight#1507",
            desk="GameRight")

        def signaled():
            path = self.home / "journal.jsonl"
            if not path.exists():
                return False
            rows = [json.loads(line) for line in
                    path.read_text(encoding="utf-8").splitlines()
                    if line.strip()]
            return any(row.get("type") == "heavy-queue.wait"
                       and row.get("job_id") == specimen
                       for row in rows)

        self.assertTrue(_poll(signaled, timeout=15), self.status_text())
        rec = self.record(specimen)
        self.assertEqual(rec["status"], "waiting")
        self.assertNotIn("started_at", rec)
        self.assertIn("wait_signaled_at", rec)
        hands = json.loads(
            (self.home / "hands" / "seat-worker.json").read_text(
                encoding="utf-8"))
        self.assertEqual(hands["worker_id"], "seat-worker")
        self.assertEqual(hands["signals"][0]["desk"], "GameRight")
        self.assertEqual(hands["signals"][0]["bound_seconds"], 1)
        shown = self.cli("hands", "--worker", "seat-worker", expect=0).stdout
        self.assertIn(specimen, shown)
        self.assertIn("signaled", self.status_text())


@unittest.skipUnless(
    sys.platform.startswith("linux") and hasattr(os, "fork"),
    "the zombie form is a Linux /proc specimen")
class ZombieLivenessTests(unittest.TestCase):
    """The check's own read against the zombie form itself
    (issue #1410): a wrapper standing in state Z over a
    dead worker, its stamp intact."""

    def test_a_zombie_reads_dead_and_a_live_process_reads_alive(self):
        module = _load()
        live = os.fork()
        if live == 0:
            try:
                time.sleep(30)
            finally:
                os._exit(0)
        zombie = os.fork()
        if zombie == 0:
            os._exit(0)
        try:
            live_stamp = module._proc_stamp(live)
            self.assertIsNotNone(live_stamp)
            self.assertTrue(module.pid_alive(live, live_stamp))
            self.assertFalse(module.pid_alive(live, live_stamp + 1))

            def is_zombie():
                return module._proc_state(zombie) == "Z"

            self.assertTrue(_poll(is_zombie, timeout=10),
                            "the specimen never stood in state Z")
            # The defect's ground: the zombie's stamp still
            # reads back, matching — and the read must still
            # call it dead.
            zombie_stamp = module._proc_stamp(zombie)
            self.assertIsNotNone(zombie_stamp)
            self.assertFalse(module.pid_alive(zombie, zombie_stamp))
            self.assertFalse(module.pid_alive(zombie))
        finally:
            os.kill(live, 15)
            os.waitpid(live, 0)
            os.waitpid(zombie, 0)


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
