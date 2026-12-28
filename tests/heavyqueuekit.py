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


class HeavyQueueFixture(unittest.TestCase):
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
    def cli(self, *args, expect=None):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--home", str(self.home),
             *[str(a) for a in args]],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=120,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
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
