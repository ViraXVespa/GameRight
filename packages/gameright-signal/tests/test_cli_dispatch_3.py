from __future__ import annotations
from clidispatchkit import *  # noqa: F401,F403
import json
from clidispatchkit import _run


class CliDispatch_part3:
    def test_queue_commands_via_cli(self):
        """The resource queue system (GR #1726) driven through
        the CLI surface: the entries listed, a job submitted,
        admitted by a runner pass, waited on to its outcome,
        the queue's face read, and the monitor's fold read off
        the journal the carriage wrote."""
        logs = self.tmp_path / "logs"
        config = self.tmp_path / "queues.json"
        config.write_text(json.dumps({"resources": [{
            "name": "gpu", "state_dir": "gpu-state", "cap": 1,
            "enforcement": "on", "classes": [{"name": "gpu"}],
            "journal": str(self.tmp_path / "journal.db")}]}),
            encoding="utf-8")
        base = ["--config", str(config), "--resource", "gpu"]

        code, out = _run(["signal", "queue-resources", "--config", str(config)], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("gpu: cap 1", out)

        code, out = _run(["signal", "queue-submit", *base, "--title", "cli job",
                          "--by", "seat", "--job-class", "gpu",
                          "--job-command", "echo carried"], logs)
        self.assertEqual(code, 0, out)
        job = next(line.split()[1] for line in out.splitlines()
                   if line.startswith("submitted "))

        code, out = _run(["signal", "queue-wait", *base, "--job", job,
                          "--timeout", "30"], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("succeeded", out)

        code, out = _run(["signal", "queue-status", *base], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("succeeded 1", out)

        code, out = _run(["signal", "queue-run", *base], logs)
        self.assertEqual(code, 0, out)

        code, out = _run(["signal", "queue-monitor", "--journal",
                          str(self.tmp_path / "journal.db"),
                          "--resource", "gpu"], logs)
        self.assertEqual(code, 0, out)
        self.assertIn("last finished", out)

        code, out = _run(["signal", "queue-submit", *base, "--title", "bad",
                          "--by", "seat", "--job-class", "nope",
                          "--job-command", "true"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("unknown class 'nope'", out)
