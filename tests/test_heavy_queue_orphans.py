from heavyqueuekit import *  # noqa: F401,F403
from heavyqueuekit import HeavyQueueFixture
from heavyqueuekit import _load, _poll  # noqa: F401

class HeavyQueueOrphansTests(HeavyQueueFixture):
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
