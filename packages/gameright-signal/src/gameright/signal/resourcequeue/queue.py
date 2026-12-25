from __future__ import annotations
import json
import os
import time
from datetime import datetime
from pathlib import Path
from .model import ClassRule, JournalCarriage, QUEUED, QueueRefusal, REFUSED, RUNNING, ResourceEntry, _locked, _new_job_id
from .running import QueueRunning


class ResourceQueue(QueueRunning):
    """The queue over one config entry: submit, admit, run,
    wait, status — the one general design."""

    def __init__(self, entry: ResourceEntry, carriage: JournalCarriage | None = None):
        self.entry = entry
        self._carriage = carriage
        self._carriage_error = ""

    # -- the carriage, resolved lazily and held open -----------
    def _journal(self) -> JournalCarriage | None:
        if self._carriage is None and self.entry.journal and not self._carriage_error:
            try:
                self._carriage = JournalCarriage(self.entry.journal)
            except Exception as exc:
                self._carriage_error = f"{type(exc).__name__}: {exc}"
        return self._carriage

    def _carry(self, record: dict, kind: str, reason: str = "") -> None:
        carriage = self._journal()
        if carriage is None:
            if self.entry.journal and self._carriage_error:
                record["carriage_error"] = self._carriage_error
            return
        error = carriage.transition(self.entry, record, kind, reason=reason)
        if error:
            record["carriage_error"] = error

    # -- records -------------------------------------------------
    @property
    def _jobs_dir(self) -> Path:
        return Path(self.entry.state_dir) / "jobs"

    @property
    def _logs_dir(self) -> Path:
        return Path(self.entry.state_dir) / "logs"

    def _ensure(self) -> None:
        self._jobs_dir.mkdir(parents=True, exist_ok=True)
        self._logs_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, job_id: str) -> Path:
        return self._jobs_dir / f"{job_id}.json"

    def record(self, job_id: str) -> dict | None:
        try:
            return json.loads(self._path(job_id).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def records(self) -> list[dict]:
        self._ensure()
        out = []
        for path in sorted(self._jobs_dir.glob("*.json")):
            try:
                out.append(json.loads(path.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
        out.sort(key=lambda r: (r.get("submitted_seq", 0), r.get("id", "")))
        return out

    def _save(self, record: dict) -> None:
        self._ensure()
        tmp = self._path(record["id"]).with_suffix(".json.tmp")
        tmp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        os.replace(tmp, self._path(record["id"]))

    # -- submit ----------------------------------------------------
    def submit(self, *, title: str, submitted_by: str, job_class: str,
               command: str = "", argv: tuple = (), cwd: str = "",
               issue: str = "", door: str = "", priority: int = 0) -> dict:
        """Admit one job, or refuse it in plain words. The
        payload must stand complete at entry — the ready-to-run
        law: a command (a string for the shell, or an argv list),
        a declared class the entry accepts, a title and a
        submitter. An enforcement-off entry records the job in
        the off mode and admits it at once, as the specimens do."""
        refusal = self._admission_refusal(
            title=title, submitted_by=submitted_by, job_class=job_class,
            command=command, argv=argv, cwd=cwd)
        if refusal:
            record = {
                "id": _new_job_id(title or "job"), "title": title,
                "submitted_by": submitted_by, "class": job_class,
                "status": REFUSED, "reason": refusal,
            }
            self._carry(record, REFUSED, reason=refusal)
            raise QueueRefusal(refusal)
        with _locked(self.entry):
            record = {
                "id": _new_job_id(title),
                "title": title,
                "submitted_by": submitted_by,
                "class": job_class,
                "command": command,
                "argv": list(argv),
                "cwd": cwd,
                "issue": issue,
                "door": door,
                "priority": priority,
                "status": QUEUED,
                "submitted_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                "submitted_seq": time.time_ns(),
                "enforcement": self.entry.enforcement,
                "started_at": None,
                "finished_at": None,
                "exit_code": None,
            }
            self._save(record)
            self._carry(record, QUEUED)
            self._save(record)
        if self.entry.enforcement == "off":
            self.admit()
        return record

    def _admission_refusal(self, *, title, submitted_by, job_class,
                           command, argv, cwd) -> str:
        if self.entry.enforcement not in ("on", "off"):
            return (f"the {self.entry.name} entry's enforcement is "
                    f"{self.entry.enforcement!r} (accepted: on, off) — "
                    "an unreadable setting refuses submits, never defaults")
        if not title or not title.strip():
            return "a job carries a title — name the work the queue is holding"
        if not submitted_by or not submitted_by.strip():
            return "a job names its submitter (--by) — the record states who waits on it"
        rule = self.entry.class_rule(job_class) if job_class else None
        if rule is None:
            known = ", ".join(r.name for r in self.entry.classes) or "none"
            return (f"unknown class {job_class!r} for resource {self.entry.name!r} "
                    f"(accepted: {known}) — a job declares its class; "
                    "tenancy is by explicit declaration only")
        if not command and not argv:
            return ("a job carries its command at submit — preparation is the "
                    "price of entering the queue, not work at its head")
        if cwd and not Path(cwd).is_dir():
            return f"the job's working directory does not stand: {cwd}"
        return ""

    # -- the runner: admit, then execute detached ------------------
    def admit(self) -> list[str]:
        """One runner pass: start queued jobs while the cap
        leaves room. Counting classes wait for a free slot;
        non-counting classes start at once. Returns the ids
        started in this pass."""
        started: list[str] = []
        with _locked(self.entry):
            records = self.records()
            running = [r for r in records if r.get("status") == RUNNING]
            room = self.entry.cap - sum(
                1 for r in running
                if (self.entry.class_rule(r.get("class", "")) or ClassRule("")).counts_against_cap)
            queued = [r for r in records if r.get("status") == QUEUED]
            queued.sort(key=lambda r: (-int(r.get("priority", 0)), r.get("submitted_seq", 0)))
            for record in queued:
                rule = self.entry.class_rule(record.get("class", ""))
                counts = rule.counts_against_cap if rule else True
                if counts and room <= 0:
                    continue
                record["status"] = RUNNING
                record["started_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
                self._save(record)
                self._carry(record, RUNNING)
                self._save(record)
                if counts:
                    room -= 1
                started.append(record["id"])
        for job_id in started:
            self._spawn(job_id)
        return started


def _run_one_main() -> int:
    """The detached executor's entry: the entry and the job
    arrive in the environment the runner stamped."""
    entry = ResourceEntry.from_dict(
        json.loads(os.environ["GAMERIGHT_RQ_ENTRY"]), Path.cwd())
    queue = ResourceQueue(entry)
    return queue.run_one(os.environ["GAMERIGHT_RQ_JOB"])
