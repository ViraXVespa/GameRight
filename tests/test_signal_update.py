"""The signal deployment-update script (issue #1040):
stop, pull, reinstall, restart, verify — as one act.

The proof the issue names:

- an update completes under the script with the
  journal's count and chain verified at both ends, in
  the endpoint's own terms, the steps in their
  stated order;
- a run against a deliberately broken install stops
  at the failing check and changes nothing past it —
  no restart is ever sent;
- a journal whose chain does not verify before the
  update stops the run at the first step: nothing is
  stopped, pulled, or installed over it.

The host is a fake `ssh`: it decodes each
-EncodedCommand act, classifies it by the step it
carries, answers as the deployment would, and logs
the classification of every act it receives — the
log is the order proof. The journal readings are the
endpoint's own form (the `signal tail` chain line),
so the verification the script performs is the real
one, over a doubled transport.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "signal-update.py"

FAKE_SSH = r'''
import base64, os, sys
argv = sys.argv[1:]
encoded = argv[argv.index("-EncodedCommand") + 1]
ps = base64.b64decode(encoded).decode("utf-16-le")
log = os.environ["FAKE_SSH_LOG"]
def note(name):
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(name + "\n")
if "signal tail" in ps:
    note("tail")
    if os.environ.get("FAKE_SSH_CHAIN") == "broken":
        print("chain verifies: False over 99 events; total 100")
        sys.exit(1)
    print("1\tworker.started\ta worker [authored via test]")
    print("chain verifies: True over 100 events; total 100")
    sys.exit(0)
if "Stop-ScheduledTask" in ps:
    note("stop")
    print("DOWN")
    sys.exit(0)
if "reset --hard" in ps:
    note("pull")
    print("HEAD " + "f" * 40)
    sys.exit(0)
if "uv pip install" in ps:
    note("install")
    if os.environ.get("FAKE_SSH_BROKEN") == "install":
        print("error: failed to build the distribution")
        sys.exit(1)
    print("VERSION 0.3.4")
    sys.exit(0)
if "Start-ScheduledTask" in ps:
    note("start")
    print("HEALTH OK")
    sys.exit(0)
sys.exit(1)
'''


def _load():
    spec = importlib.util.spec_from_file_location("signal_update", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SignalUpdateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.log = tmp / "calls.log"
        self.log.write_text("", encoding="utf-8")
        ssh = tmp / "ssh"
        ssh.write_text(f"#!{sys.executable}\n" + FAKE_SSH, encoding="utf-8")
        ssh.chmod(ssh.stat().st_mode | stat.S_IXUSR)
        self.ssh = ssh
        self.env = dict(os.environ)
        self.env["FAKE_SSH_LOG"] = str(self.log)

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, env_extra=None):
        env = dict(self.env)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(SCRIPT),
             "--ssh", str(self.ssh), "--ssh-config", "",
             "--target", "fake-host"],
            capture_output=True, text=True, env=env, timeout=120)

    def _steps(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").split()

    def test_update_completes_with_journal_verified_at_both_ends(self):
        run = self._run()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(self._steps(),
                         ["tail", "stop", "pull", "install", "start", "tail"])
        self.assertIn("verify-before: chain verifies over 100 events; "
                      "total 100", run.stdout)
        self.assertIn("verify-after: chain verifies over 100 events; "
                      "total 100 (before 100)", run.stdout)
        self.assertIn(f"RESULT PASS head={'f' * 40} signal=0.3.4 "
                      f"journal=100->100", run.stdout)

    def test_broken_install_stops_and_never_restarts(self):
        run = self._run({"FAKE_SSH_BROKEN": "install"})
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("SIGNAL: step reinstall", run.stdout)
        self.assertEqual(self._steps(), ["tail", "stop", "pull", "install"])
        self.assertNotIn("start", self._steps())

    def test_broken_chain_stops_before_anything_is_touched(self):
        run = self._run({"FAKE_SSH_CHAIN": "broken"})
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("SIGNAL: step verify-before", run.stdout)
        self.assertIn("chain does not verify", run.stdout)
        self.assertEqual(self._steps(), ["tail"])


class BaseDefaultTests(unittest.TestCase):
    def test_base_default_names_the_standing_root(self):
        tools = str(ROOT / "tools")
        if tools not in sys.path:
            sys.path.insert(0, tools)
        from signal_update import cli
        captured = {}

        def fake_update(remote, base, task_name, port):
            captured["base"] = base
            return {"head": "f" * 40, "version": "0.0.0",
                    "total_before": 0, "total_after": 0}

        standing = cli.update
        cli.update = fake_update
        try:
            rc = cli.main(["--ssh-config", ""])
        finally:
            cli.update = standing
        self.assertEqual(rc, 0)
        self.assertEqual(captured["base"],
                         r"C:\Users\Vira\GameRight\signal")


class EncodingTests(unittest.TestCase):
    def test_encoded_command_round_trips_as_utf16le(self):
        module = _load()
        ps = "$base = 'C:\\Users\\Vira\\GameRight\\signal'\nWrite-Output 'DOWN'\n"
        decoded = base64.b64decode(module._encode(ps)).decode("utf-16-le")
        self.assertEqual(decoded, ps)

    def test_tail_parse_reads_the_chain_line(self):
        module = _load()
        match = module._CHAIN_RE.search(
            "noise\nchain verifies: True over 1031 events; total 1031\n")
        self.assertEqual(match.groups(), ("True", "1031", "1031"))


if __name__ == "__main__":
    unittest.main()
