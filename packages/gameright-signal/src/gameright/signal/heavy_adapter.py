from __future__ import annotations

"""**The heavy-CPU queue's adapter** (GR #2047): the
Resource Monitor's second leg, in the GPU leg's form.

The design (GR #1726, design/signal-resource-monitor.md)
is one monitor over both queues. The GPU leg stands: the
queue poller runs ``queue_adapter`` over the laptop
queue's records, derives its lifecycle as envelope events,
and the domain serve lands them as ``resource_queue``
rows. The heavy-CPU queue — the house-local queue beside
this deployment, submit / wait / status over one JSON
record per job — wrote nothing into the domain layer at
all: its rows never stood, and the heavy-job-overrun
standing condition, whose derivation reads the
heavy-cpu rows, had no ground to stand on.

This adapter is that leg. A source reads the heavy
queue's state directory (``jobs/<id>.json``, one record
per job — the queue's own cross-seat truth); the differ
carries the GPU adapter's discipline whole:

- The first poll **primes silently**: standing state is
  recorded so its later transitions diff correctly, and
  emits nothing — there is no backfill.
- A job first seen already done completes the chain
  (queued, started, terminal, each marked ``catch_up``),
  in the source's own order, so the movement the polls
  missed stands on the record whole.
- A failed read is UNKNOWN, never idle: no events, no
  state change, the error named on the adapter's health.

The records' own vocabulary maps onto the carriage's:
``waiting`` is queued, ``running`` is started, ``done``
is finished, ``failed`` is failed. A ``spilled`` job (a
suite the queue spilled to the GPU host) stands
non-terminal here, exactly as its own queue reads it —
its terminal arrives when the record reaches done or
failed through the spill result. Submit refusals write
no record in the heavy queue, so no refused transition
is derivable from its records and none is fabricated.

Each event carries the job's record in its refs (the
serve's read point): the class the record declares, its
submitter, its own stamps. The rows this lands therefore
carry their class — the overrun condition's per-class
bounds read real classes, not a default.
"""
import json
import time
from pathlib import Path

from .envelope import Event, make_event
from .queue_model import QueueReadError, epoch_of


INGRESS = "heavy-queue"

JOB_QUEUED = "heavy.job_queued"
JOB_STARTED = "heavy.job_started"
JOB_FINISHED = "heavy.job_finished"
JOB_FAILED = "heavy.job_failed"

# The heavy queue's record states, in the carriage's
# words. A state outside this map derives nothing.
_STATE_KIND = {
    "waiting": "queued",
    "running": "started",
    "done": "finished",
    "failed": "failed",
    "spilled": "spilled",
}


def _short(title: str, limit: int = 90) -> str:
    title = " ".join(str(title).split())
    return title if len(title) <= limit else title[: limit - 1] + "…"


class HeavyQueueSource:
    """Reads the heavy queue's state directory: one JSON
    record per job under ``jobs/``. A state directory that
    cannot be read whole is a failed read (QueueReadError),
    never a silent empty queue."""

    def __init__(self, state_dir: str | Path):
        self._jobs_dir = Path(state_dir) / "jobs"

    def records(self) -> dict[str, dict]:
        if not self._jobs_dir.is_dir():
            raise QueueReadError(
                f"heavy queue read failed: no jobs directory at "
                f"{self._jobs_dir} — the queue's state is UNKNOWN, "
                f"never an empty queue")
        try:
            paths = sorted(self._jobs_dir.glob("*.json"))
        except OSError as exc:
            raise QueueReadError(
                f"heavy queue read failed: {exc}") from exc
        records: dict[str, dict] = {}
        for path in paths:
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError,
                    json.JSONDecodeError) as exc:
                raise QueueReadError(
                    f"heavy queue read failed on {path.name}: "
                    f"{exc}") from exc
            job_id = str(record.get("id") or path.stem)
            records[job_id] = record
        return records


class HeavyAdapter:
    """Diffs successive reads of the heavy queue's records
    into envelope events. State is held only as the
    announced sets the next diff needs, in the GPU
    adapter's form; the serve's rows are the durable
    record. ``poll()`` returns the events one read derives,
    appending each to the sink first when one is attached
    (any object with the journal's ``append(event)``
    shape)."""

    def __init__(self, source: HeavyQueueSource, sink=None):
        self._source = source
        self._sink = sink
        self._primed = False
        self._announced_queued: set[str] = set()
        self._announced_started: set[str] = set()
        self._announced_terminal: set[str] = set()  # id + finished_at
        self.last_error: str | None = None
        self.last_error_at: float | None = None
        self.last_good_at: float | None = None

    def health(self) -> dict:
        return {
            "last_poll_ok": self.last_error is None,
            "last_error": self.last_error,
            "last_error_at": self.last_error_at,
            "last_good_at": self.last_good_at,
        }

    # -- the poll ---------------------------------------------------

    def poll(self) -> list[Event]:
        try:
            records = self._source.records()
        except QueueReadError as exc:
            # UNKNOWN, never idle: no events, no state change.
            self.last_error = str(exc)
            self.last_error_at = time.time()
            return []
        self.last_error = None
        taken_at = time.time()
        self.last_good_at = taken_at
        if not self._primed:
            self._prime(records)
            self._primed = True
            return []
        events: list[Event] = []
        for job_id in sorted(
                records,
                key=lambda j: (str(records[j].get("created_at") or ""),
                               j)):
            events += self._transitions(job_id, records[job_id],
                                        taken_at)
        if self._sink is not None:
            for event in events:
                self._sink.append(event)
        return events

    def _prime(self, records: dict[str, dict]) -> None:
        """The baseline poll: record what already stands so
        its later transitions diff correctly, emitting
        nothing."""
        for job_id, record in records.items():
            kind = _STATE_KIND.get(str(record.get("status") or ""))
            if kind is None:
                continue
            self._announced_queued.add(job_id)
            if kind in ("started", "finished", "failed"):
                self._announced_started.add(job_id)
            if kind in ("finished", "failed"):
                self._announced_terminal.add(
                    job_id + "@" + str(record.get("finished_at")))

    # -- transitions --------------------------------------------------

    def _transitions(self, job_id: str, record: dict,
                     taken_at: float) -> list[Event]:
        kind = _STATE_KIND.get(str(record.get("status") or ""))
        if kind is None:
            return []
        events: list[Event] = []
        if kind == "queued":
            if job_id not in self._announced_queued:
                self._announced_queued.add(job_id)
                events.append(self._event(
                    JOB_QUEUED, record, taken_at,
                    occurred_at=epoch_of(record.get("created_at"),
                                         taken_at),
                    source_key=f"heavy-queue:job:{job_id}:queued",
                    refs={},
                    summary=f"Heavy job queued: "
                            f"{_short(record.get('title') or job_id)}"))
            return events
        if kind == "spilled":
            # Standing, non-terminal: the job left the local
            # queue for the GPU host; its own record carries
            # the terminal when the spill result lands.
            if job_id not in self._announced_queued:
                self._announced_queued.add(job_id)
                events.append(self._event(
                    JOB_QUEUED, record, taken_at,
                    occurred_at=epoch_of(record.get("created_at"),
                                         taken_at),
                    source_key=f"heavy-queue:job:{job_id}:queued",
                    refs={},
                    summary=f"Heavy job queued: "
                            f"{_short(record.get('title') or job_id)}"))
            return events
        # started, finished, failed: the chain completes in
        # source order for any half the polls missed.
        if job_id not in self._announced_queued:
            self._announced_queued.add(job_id)
            events.append(self._event(
                JOB_QUEUED, record, taken_at,
                occurred_at=epoch_of(record.get("created_at")
                                     or record.get("started_at"),
                                     taken_at),
                source_key=f"heavy-queue:job:{job_id}:queued",
                refs={"catch_up": True},
                summary=f"Heavy job queued: "
                        f"{_short(record.get('title') or job_id)} "
                        f"(first seen {kind}; chain completed)"))
        if job_id not in self._announced_started:
            self._announced_started.add(job_id)
            events.append(self._event(
                JOB_STARTED, record, taken_at,
                occurred_at=epoch_of(record.get("started_at")
                                     or record.get("created_at"),
                                     taken_at),
                source_key=f"heavy-queue:job:{job_id}:started",
                refs={"catch_up": True}
                if kind in ("finished", "failed") else {},
                summary=f"Heavy job started: "
                        f"{_short(record.get('title') or job_id)}"
                        + (" (first seen done; chain completed)"
                           if kind in ("finished", "failed")
                           else "")))
        if kind in ("finished", "failed"):
            stamp = job_id + "@" + str(record.get("finished_at"))
            if stamp not in self._announced_terminal:
                self._announced_terminal.add(stamp)
                events.append(self._event(
                    JOB_FINISHED if kind == "finished" else JOB_FAILED,
                    record, taken_at,
                    occurred_at=epoch_of(record.get("finished_at"),
                                         taken_at),
                    source_key=f"heavy-queue:job:{job_id}:result:"
                               f"{record.get('finished_at')}",
                    refs={"exit_code": record.get("exit_code")},
                    summary=f"Heavy job {kind}: "
                            f"{_short(record.get('title') or job_id)}"
                            + ("" if kind == "finished"
                               else f" (exit "
                                    f"{record.get('exit_code')})")))
        return events

    # -- the event ---------------------------------------------------

    def _event(self, type_: str, record: dict, taken_at: float, *,
               occurred_at: float, source_key: str, refs: dict,
               summary: str) -> Event:
        job = {
            "id": str(record.get("id") or ""),
            "title": str(record.get("title") or ""),
            "kind": str(record.get("job_class") or ""),
            "issue": str(record.get("issue") or ""),
            "created_at": str(record.get("created_at") or ""),
            "submitted_by": str(record.get("submitted_by") or ""),
        }
        full_refs = {
            "job_id": job["id"],
            "job_title": job["title"],
            "issue": job["issue"],
            "job_class": job["kind"],
            "door": str(record.get("door") or ""),
            "job": job,
        }
        full_refs.update(refs)
        return make_event(
            type_,
            occurred_at=occurred_at,
            observed_at=taken_at,
            provenance="observed",
            source_key=source_key,
            source_record={"job": job},
            ingress=INGRESS,
            worker=job["submitted_by"],
            refs=full_refs,
            summary=summary,
        )
