"""The resource queue system (GR #1726) — one queue design,
with the resources it serves standing as config entries in it.

The design of record (GR #1721, the Author's Piece 1 and her
Question 1 answer): the Resource Monitor is the configurable
GameRight monitor for the resources the signal chain tracks, and
"both the CPU and GPU queues should be the same general design,
so they should both be separate config entries in a single
resoure queue system in GameRight" ("resoure" as transmitted).
This module is that system. It replaces the built state the
series supersedes: the GPU queue journaled by an outside poller
(the queue adapter), the heavy-CPU queue standing in a house
system writing nothing to the journal — one resource inside the
system's carriage, the other outside it entirely.

The general design is the two house specimens' shared shape
(the laptop queue, the local heavy-job queue — one design
already standing twice, adopted here rather than reinvented):

- **submit / wait / status**, over one JSON record per job —
  the record is the cross-seat truth, read by any seat.
- **Job ids** of the adopted form: ``YYYYMMDD-HHMMSS-slug-rand4``.
- **A runner admits** queued jobs under the resource's cap
  (one by default), oldest first by priority then submission
  order; every job's execution is a detached executor process
  that writes its own record, so a job survives the runner —
  the runner only admits.
- **Ready-to-run is the price of entry** (the queue law): a
  submission carries its whole payload — the command, its class,
  its working directory — or is refused at submit, naming what
  is missing or bad. Preparation is not work that happens at
  the queue's head.
- **Admission is declared, never derived**: a job names its
  class; the entry's config names the classes it accepts and
  whether each counts against the cap (the gate class's lesson:
  a class the config marks non-counting is admitted at once and
  never waits behind a capped tenant). An unknown class is
  refused at submit, naming the bad value.
- **The setting stands on the face**: each entry carries its
  enforcement (on/off, the toggleable setting) and its cap; an
  entry's status states both. With enforcement off, a submitted
  job is still recorded — its record stamps the mode — and runs
  at once, without queuing.
- **wait's exit codes** are the laptop queue's: 0 when the job
  succeeded, the job's own exit code (or 1) when it failed, 3
  when it was refused, 2 when the wait timed out or the job is
  unknown.

What differs from the specimens is the carriage. A queue
standing in this system journals its own lifecycle — queued,
started, finished, failed, refused — into the signal journal
through the system's own carriage (the ``JournalCarriage``
below, ingress ``resource-monitor``), instead of an outside
poller deriving the same movements from its files after the
fact. The queue's records remain its operational truth (the
queue is a resource's guard: a journal outage must never idle
the card), so a carriage failure is stamped on the job's record
and named in the entry's status — visible, never silent, never
blocking. The monitor's read of that carriage — the fold a
consumer pulls at start — stands in ``resourcemonitor.py``.

Execution note: an admitted job's executor is this module
re-invoked (``_run-one``) as a detached process under the same
interpreter; it runs the job's command (an argv list directly,
or a command string through the platform shell), writes the
combined output to the job's log, and stamps the terminal state
on the record before journaling it.
"""

from __future__ import annotations

import json
import os
import random
import re
import string
import subprocess
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

INGRESS = "resource-monitor"

QUEUED = "queued"
RUNNING = "running"
SUCCEEDED = "succeeded"
FAILED = "failed"
REFUSED = "refused"
TERMINAL = (SUCCEEDED, FAILED, REFUSED)

EVENT_TYPES = {
    QUEUED: "resource.job_queued",
    RUNNING: "resource.job_started",
    SUCCEEDED: "resource.job_finished",
    FAILED: "resource.job_failed",
    REFUSED: "resource.job_refused",
}


class QueueRefusal(Exception):
    """An admission refusal, in plain words naming the bad value
    or the missing piece. A refusal is a submit-time outcome:
    nothing queues, and the carriage journals it — the failed
    ones are the actionable ones."""


# ------------------------------------------------------------------
# The config: resources as entries in one system
# ------------------------------------------------------------------

@dataclass(frozen=True)
class ClassRule:
    """One job class an entry accepts. ``counts_against_cap``
    is the gate class's lesson carried as data: a non-counting
    class is admitted the moment the runner sees it and never
    waits behind a capped tenant."""

    name: str
    counts_against_cap: bool = True

    @classmethod
    def from_value(cls, value) -> "ClassRule":
        if isinstance(value, str):
            return cls(name=value)
        return cls(
            name=str(value["name"]),
            counts_against_cap=bool(value.get("counts_against_cap", True)),
        )


@dataclass(frozen=True)
class ResourceEntry:
    """One resource the system serves: a queue of its own, of
    the one general design, declared by its config entry."""

    name: str
    state_dir: str
    cap: int = 1
    enforcement: str = "on"
    classes: tuple = ()
    journal: str = ""

    @classmethod
    def from_dict(cls, data: dict, base: Path) -> "ResourceEntry":
        state = Path(str(data.get("state_dir", "")))
        if not state.is_absolute():
            state = base / state
        return cls(
            name=str(data["name"]),
            state_dir=str(state),
            cap=int(data.get("cap", 1)),
            enforcement=str(data.get("enforcement", "on")),
            classes=tuple(ClassRule.from_value(c) for c in data.get("classes", ())),
            journal=str(data.get("journal", "")),
        )

    def class_rule(self, name: str) -> ClassRule | None:
        for rule in self.classes:
            if rule.name == name:
                return rule
        return None


@dataclass(frozen=True)
class QueueConfig:
    """The system's config document: the resource entries, and
    where the document stands (relative state dirs resolve
    against the document's own directory)."""

    entries: dict = field(default_factory=dict)
    source: str = ""

    @classmethod
    def from_dict(cls, data: dict, base: Path, source: str) -> "QueueConfig":
        entries = {}
        for item in data.get("resources", ()):
            entry = ResourceEntry.from_dict(item, base)
            entries[entry.name] = entry
        return cls(entries=entries, source=source)

    @classmethod
    def load(cls, path: str | Path) -> "QueueConfig":
        path = Path(path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise QueueRefusal(f"queue config unreadable at {path}: {exc}")
        return cls.from_dict(data, path.resolve().parent, str(path))

    @classmethod
    def packaged(cls) -> "QueueConfig":
        """The entries the package ships — the house's two
        resources (see data/resource-queues.json). Their state
        dirs resolve against the current directory: a deployment
        writes its own config naming its own dirs, as the
        specimens' settings files stand beside their queues."""
        path = Path(__file__).resolve().parent / "data" / "resource-queues.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_dict(data, Path.cwd(), f"packaged defaults ({path.name})")

    def entry(self, name: str) -> ResourceEntry:
        entry = self.entries.get(name)
        if entry is None:
            known = ", ".join(sorted(self.entries)) or "none"
            raise QueueRefusal(f"unknown resource {name!r} (the config declares: {known})")
        return entry


# ------------------------------------------------------------------
# The carriage: the queue's lifecycle, journaled by the system
# ------------------------------------------------------------------

class JournalCarriage:
    """Appends one journal event per lifecycle transition, in
    the envelope's form. Provenance ``reported``: the queue is
    the actor, and its record is its own report — the journal
    is where the system keeps it. A failed append is returned
    to the caller to stamp on the job's record, never raised
    into the queue's operation."""

    def __init__(self, journal_target: str):
        from .journal import open_journal

        self._journal = open_journal(journal_target)

    def transition(self, entry: ResourceEntry, record: dict, kind: str, *,
                   reason: str = "") -> str:
        from .envelope import make_event

        now = time.time()
        refs = {
            "resource": entry.name,
            "job": record["id"],
            "class": record.get("class", ""),
            "submitted_by": record.get("submitted_by", ""),
        }
        if record.get("issue"):
            refs["issue"] = record["issue"]
        if record.get("door"):
            refs["door_ref"] = record["door"]
        if reason:
            refs["reason"] = reason
        try:
            event = make_event(
                EVENT_TYPES[kind],
                occurred_at=float(record.get("finished_at_epoch") or now) if kind in TERMINAL else now,
                observed_at=now,
                provenance="reported",
                source_key=f"resource:{entry.name}:{record['id']}",
                source_record={k: record.get(k) for k in
                               ("id", "title", "class", "status", "exit_code")},
                ingress=INGRESS,
                summary=f"{entry.name} job {kind}: {record.get('title', '')}",
                refs=refs,
            )
            self._journal.append(event)
            return ""
        except Exception as exc:  # the carriage never blocks the queue
            return f"{type(exc).__name__}: {exc}"

    def close(self) -> None:
        self._journal.close()


# ------------------------------------------------------------------
# The queue over one entry
# ------------------------------------------------------------------

def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:40] or "job"


def _new_job_id(title: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rand = "".join(random.choices(string.ascii_lowercase + string.digits, k=4))
    return f"{stamp}-{_slugify(title)}-{rand}"


@contextmanager
def _locked(entry: ResourceEntry):
    """One lock around every state mutation of an entry, so
    concurrent seats and the runner never interleave a record
    write. flock where the platform has it, msvcrt on Windows,
    an exclusive-create spin as the floor."""
    state = Path(entry.state_dir)
    state.mkdir(parents=True, exist_ok=True)
    handle = open(state / "queue.lock", "a+")
    try:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if sys.platform == "win32":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_UN)
        finally:
            handle.close()


class ResourceQueue:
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


def _run_one_main() -> int:
    """The detached executor's entry: the entry and the job
    arrive in the environment the runner stamped."""
    entry = ResourceEntry.from_dict(
        json.loads(os.environ["GAMERIGHT_RQ_ENTRY"]), Path.cwd())
    queue = ResourceQueue(entry)
    return queue.run_one(os.environ["GAMERIGHT_RQ_JOB"])


if __name__ == "__main__":
    raise SystemExit(_run_one_main())
