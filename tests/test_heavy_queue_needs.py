from heavyqueuekit import *  # noqa: F401,F403
from heavyqueuekit import HeavyQueueFixture
from heavyqueuekit import _load, _poll  # noqa: F401

class HeavyQueueNeedsTests(HeavyQueueFixture):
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
