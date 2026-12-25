from __future__ import annotations
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from .model import FAILED, QUEUED, REFUSED, RUNNING, SUCCEEDED, _locked


class QueueRunning:
    def _spawn(self, job_id: str) -> None:
        env = dict(os.environ)
        # The executor re-invokes this module under the same
        # interpreter; it resolves the package the way the
        # admitting process did, so the path travels with it.
        env["PYTHONPATH"] = os.pathsep.join(
            [p for p in sys.path if p] +
            ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
        env["GAMERIGHT_RQ_JOB"] = job_id
        env["GAMERIGHT_RQ_ENTRY"] = json.dumps({
            "name": self.entry.name, "state_dir": self.entry.state_dir,
            "cap": self.entry.cap, "enforcement": self.entry.enforcement,
            "journal": self.entry.journal,
            "classes": [{"name": r.name, "counts_against_cap": r.counts_against_cap}
                        for r in self.entry.classes],
        })
        try:
            subprocess.Popen(
                [sys.executable, "-m", "gameright.signal.resourcequeue"],
                env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
        except OSError as exc:
            with _locked(self.entry):
                record = self.record(job_id)
                if record and record.get("status") == RUNNING:
                    record["status"] = FAILED
                    record["exit_code"] = 1
                    record["reason"] = f"the executor could not start: {exc}"
                    record["finished_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
                    record["finished_at_epoch"] = time.time()
                    self._save(record)
                    self._carry(record, FAILED, reason=record["reason"])
                    self._save(record)

    def run_one(self, job_id: str) -> int:
        """The executor's act: run the job's command, write its
        log, stamp the terminal state. Returns the exit code."""
        record = self.record(job_id)
        if record is None:
            return 1
        log_path = self._logs_dir / f"{job_id}.log"
        self._ensure()
        try:
            if record.get("argv"):
                proc = subprocess.run(
                    list(record["argv"]), cwd=record.get("cwd") or None,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            else:
                proc = subprocess.run(
                    record.get("command", ""), shell=True, cwd=record.get("cwd") or None,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            output, code = proc.stdout or "", proc.returncode
        except OSError as exc:
            output, code = f"the command could not run: {exc}\n", 1
        log_path.write_text(output, encoding="utf-8")
        with _locked(self.entry):
            record = self.record(job_id) or record
            record["exit_code"] = code
            record["status"] = SUCCEEDED if code == 0 else FAILED
            record["finished_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
            record["finished_at_epoch"] = time.time()
            self._save(record)
            self._carry(record, record["status"])
            self._save(record)
        return code

    # -- wait / status ----------------------------------------------
    def wait(self, job_id: str, timeout: float | None = None,
             interval: float = 0.25) -> int:
        """The wait discipline, in the laptop queue's exit
        codes: 0 succeeded; the job's own exit code (or 1) when
        it failed; 3 when it was refused; 2 when the wait timed
        out or the job is unknown."""
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            record = self.record(job_id)
            if record is None:
                return 2
            status = record.get("status")
            if status == SUCCEEDED:
                return 0
            if status == FAILED:
                code = record.get("exit_code")
                return code if isinstance(code, int) and code != 0 else 1
            if status == REFUSED:
                return 3
            if deadline is not None and time.monotonic() >= deadline:
                return 2
            time.sleep(interval)

    def status(self, job_id: str = "") -> dict:
        """The entry's face — its setting stated, its tenant and
        its waiting named — or one job's record."""
        if job_id:
            record = self.record(job_id)
            return {"resource": self.entry.name, "job": record} if record else {
                "resource": self.entry.name, "job": None,
                "unknown": f"no job {job_id!r} stands in the {self.entry.name} queue"}
        records = self.records()
        by_status: dict[str, int] = {}
        for record in records:
            by_status[record.get("status", "")] = by_status.get(record.get("status", ""), 0) + 1
        face = {
            "resource": self.entry.name,
            "enforcement": self.entry.enforcement,
            "cap": self.entry.cap,
            "state_dir": self.entry.state_dir,
            "journal": self.entry.journal or "no journal carriage declared",
            "counts": by_status,
            "running": [r["id"] for r in records if r.get("status") == RUNNING],
            "waiting": [r["id"] for r in records if r.get("status") == QUEUED],
            "carriage_error": self._carriage_error or
                next((r["carriage_error"] for r in reversed(records)
                      if r.get("carriage_error")), ""),
        }
        return face
