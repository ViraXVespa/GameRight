"""The worker runtime adapter (signaling plan §3.3) — the
adapter of record for the runtime, landed under issue #1018
from PR #967's preserved branch, where it stood as the
superset of the spine's interim deriver. The interim retires
onto this module at this landing, as the GitHub interim
retired onto ``githubadapter`` at #957's.

Carries the lifecycle of Muse workers: spawned, heartbeat,
finished, died. Two intake paths, deliberately redundant (§2):

- **Reported.** Desks and main emit through a thin dispatch/
  finish wrapper — the same act that spawns or closes out a
  worker writes the event. The derivers below
  (``report_started`` / ``report_finished``) are that seam; the
  emission-log intake is its file form, reading the append file
  ``sources.py`` states ("worker emissions through the
  file the dispatch/finish wrappers append to"). The shipped
  producer of that file is ``gameright signal emit``.
- **Observed.** A poll over the runtime's own list (a
  ``RuntimeSource``) cross-checks what the reported path missed:
  a worker that appears without a wrapper's word, a finish whose
  wrapper never fired, a heartbeat that stopped, a worker that
  vanished from the list entirely.

Emits §3.6-envelope events (envelope.py), ingress ``runtime``:

    worker.started            reported + observed
    worker.finished           reported (proof ref carried) +
                              observed (the flip in the list)
    worker.heartbeat_missed   observed only — the router turns it
                              into the worker.died signal (§5 #4)
    worker.flag_stopped       reported only (issue #1693) — the
                              surface that sees the flag reports
                              the stop in the act
    worker.flag_cleared       reported only (issue #1693) — the
                              clearance that closes the stop

Each event's ``source_key`` is a function of the source record and
the transition only — never of the intake path — so the same
movement derived by both paths keys identically and fires once:

    runtime:{worker_id}:started:{started_at:.3f}
    runtime:{worker_id}:finished:{finished_at:.3f}
    runtime:{worker_id}:heartbeat_missed:{last_heartbeat:.3f}
    runtime:{worker_id}:flag_stopped:{stopped_at:.3f}
    runtime:{worker_id}:flag_cleared:{cleared_at:.3f}

Within one adapter process, a movement derived by either path is
not re-derived by the other (the derived keys are the adapter's
scaffolding); across processes, the journal's idempotent append
on the dedupe key is the backstop. A sink with the journal's shape
(any object carrying ``append(event)``) may be attached; poll()
then appends every event it derives and still returns them.

The record's own fields ride the events whole: the worker's
viewer line and work label (#951) on the derivers that carry
them, and the record's ``parent`` in every lifecycle event's
refs — the parent field on the runtime emission form the
tree's stated form on #951 assigns to issue #1018's cure, so
the delegation tree reads from the journal at its true depth.
A record's read-only standing (#1453) rides its started
event's refs the same way, stated only where the record
states it: the pool-staffing comparison reads the class
from the fold, never from a second record.

Replaces: main's memory of who is running what. Leaves alone:
how desks brief and steer their workers.

Stated forms this adapter makes where the plan leaves the shape
to the build (flagged on issue #966, carried whole at #1018):

* **Baseline, then diff.** The first poll on each path establishes
  its baseline silently: the emission watermark starts at the
  file's standing end, the list scaffolding at the standing
  records. History is not re-reported; the journal's replay and
  the reconciler own cold-start truth.
* **The catch-up chain.** A worker first seen (after baseline)
  already finished emits its missed chain in source order —
  started, then finished — derived from the one terminal record.
* **The vanished worker.** A worker that disappears from the list
  while running is not forgotten: its last-seen record is retained
  as scaffolding, and when its declared interval passes with no
  finish and no heartbeat, the one heartbeat-missed derivation
  fires from the retained record, with ``refs["absent"]`` true.
  One derivation path for death (§5 #4's definition: a spawn
  record with no finish and no heartbeat past the declared
  interval), two triggers — present-but-stale, absent.
* **A finish's identity is its finished_at.** A finished line in
  the emission log whose record carries no ``finished_at`` is
  malformed for identity purposes and counts as an intake error,
  never an event with an invented stamp. On the observed path, a
  finished record without ``finished_at`` derives once, stamped
  at the first seeing poll, and the scaffolding prevents any
  re-derivation.
* **Heartbeats are not journal events.** The lifecycle's heartbeat
  is carried by the source record's ``last_heartbeat`` and by the
  missed derivation when it stops. The emission log's acts are
  the four wrapper acts; a well-formed line of any other act is
  ignored by stated form (``intake_ignored``), a malformed line
  is an error (``intake_errors``) — both counts stand on the
  adapter, neither is ever an event.
* **A flag act's identity is its moment (#1693).** A flag record
  carrying no moment (the wrapper record's ``at``, the flat
  record's ``emitted_at``) is malformed for identity purposes,
  on the finish's own terms: no stamp is invented for it. A
  flag record missing its form's fields — the stop's species,
  act or tree, the clearance's form — is refused the same way:
  at the conversion point in plain words, at the adapter's own
  intake as an intake error. A flag act never derives silently
  or half-formed; a stop the chain cannot state is announced
  where it died, never skipped.
* **Poll order.** One poll's events return in source order:
  sorted by ``occurred_at``, started before finished before
  heartbeat_missed at equal stamps.
* **The intake's one conversion point (#1577).** The
  emissions file carries two standing record shapes: the
  shipped wrapper's nested record (``act`` over the worker's
  own record dict — this module's file intake's shape) and
  the flat record a deployment's local emit form writes
  (``kind`` over top-level fields). ``derive_emission``
  below is the single conversion point where both shapes
  derive: a deployment's poller carrying the file into the
  journal derives through it, the way a directed record
  derives through the shipped direction builder — one
  construction, shared by every door that carries the file.
  A record in neither shape is refused in plain words
  (``EmissionRefused``): the deriver raises, never swallows,
  and the refusal is the carrying door's to announce — a
  record that dies at an intake announces itself there,
  never a silent skip the cursor passes over. The
  conversion is this boundary's alone; GR #1565's boundary
  registry absorbs it as a registered case when that
  re-derivation lands.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .direction import direction_event
from .envelope import FLAG_CLEARANCES, FLAG_SPECIES, make_event
from .sources import WorkerRecord

_TYPE_ORDER = {"worker.started": 0, "worker.flag_stopped": 1,
               "worker.flag_cleared": 2, "worker.finished": 3,
               "worker.heartbeat_missed": 4}


def _worker_from_dict(data: dict) -> WorkerRecord:
    known = {name for name in WorkerRecord.__dataclass_fields__}
    return WorkerRecord(**{k: v for k, v in data.items() if k in known})


def _snapshot(worker: WorkerRecord) -> WorkerRecord:
    """The scaffolding's copy of a record: a source that mutates
    its records in place must not rewrite what the adapter last
    saw — the vanished-worker derivation reads the retained copy."""
    return _worker_from_dict(worker.record_dict())


class EmissionRefused(ValueError):
    """An emission record the intake cannot derive, refused in
    plain words (#1577). The refusal is a visible state, not a
    silence: the deriver raises it with the reason, and the
    door carrying the record announces it where the record
    died — the carrying poller's log and its refused firing —
    before its cursor passes the line."""


def derive_emission(record, now: float, adapter: "RuntimeAdapter | None" = None):
    """One emission record through the shipped derivers — the
    intake's single conversion point (#1577).

    The emissions file's standing shapes all derive here: a
    directed record through the shipped direction builder
    (#1082), a flat record (the deployment-local emit form's
    contract: ``kind`` over top-level fields, the worker named
    by id) through the adapter's reported seam, and the
    shipped wrapper's nested record (``act`` over the worker's
    record dict) converted at this boundary into the same
    seam. Returns ``(desk, event)`` — the desk the record
    speaks for, which the carrying door resolves to its own
    publishing identity (a deployment's denomination, never
    this module's). A record in no standing shape raises
    :class:`EmissionRefused` with the reason in plain words.
    """
    if not isinstance(record, dict):
        raise EmissionRefused(
            "the record is not an object — it carries no shape "
            "the intake can read")
    adapter = adapter if adapter is not None else RuntimeAdapter()
    if "act" in record or isinstance(record.get("worker"), dict):
        return _derive_nested(record, now, adapter)
    kind = record.get("kind")
    if kind == "directed":
        refs = ({"issue_ref": record["issue_ref"]}
                if record.get("issue_ref") else {})
        event = direction_event(
            desk=record.get("desk", ""),
            worker=record.get("worker", "") or None,
            refs=refs, repo="",
            line=record.get("line", "") or "",
            now=float(record.get("emitted_at") or now),
            ingress=record.get("actor", ""))
        return record.get("desk", ""), event
    if kind in ("started", "finished", "flag-stopped", "flag-cleared"):
        worker_id = record.get("worker")
        if not isinstance(worker_id, str) or not worker_id:
            raise EmissionRefused(
                "a flat emission record carries no worker id — "
                "the record names no worker to derive")
        worker = WorkerRecord(
            worker_id=worker_id,
            sub_contact=record.get("desk", ""),
            issue_ref=record.get("issue_ref", ""),
            state="finished" if kind == "finished" else "running",
            started_at=float(record.get("started_at")
                             or record.get("emitted_at") or now),
            last_heartbeat=float(record.get("started_at")
                                 or record.get("emitted_at") or now),
            finished_at=(float(record["finished_at"])
                         if record.get("finished_at") else None),
            line=record.get("line", "") or "",
            label=record.get("label", "") or "",
            phase=record.get("phase", "") or "",
            door=record.get("door", "") or "",
            readonly=bool(record.get("readonly")),
        )
        if kind == "finished":
            return record.get("desk", ""), adapter.report_finished(
                worker, now, proof_ref=record.get("proof_ref", ""))
        if kind in ("flag-stopped", "flag-cleared"):
            # The flat flag record (#1693): the stop's fields
            # ride the record's top level, its moment is the
            # record's emitted_at — the conversion below
            # refuses a record whose moment or fields the
            # form cannot state.
            if kind == "flag-stopped":
                flag = {"species": record.get("species"),
                        "act_blocked": record.get("act_blocked"),
                        "tree": record.get("tree")}
            else:
                flag = {"clearance": record.get("clearance")}
            return record.get("desk", ""), _derive_flag(
                adapter, worker, kind, flag,
                record.get("emitted_at"), now)
        return record.get("desk", ""), adapter.report_started(worker, now)
    raise EmissionRefused(
        "the record carries neither the wrapper's nested shape "
        "(an act over a worker record) nor the flat contract's "
        "kind (started, finished, directed or a flag act) — "
        f"its kind reads {kind!r}")


def _derive_nested(record: dict, now: float, adapter: "RuntimeAdapter"):
    """The shipped wrapper's nested record, converted at the
    intake: the worker's own record dict through the adapter's
    reported seam, the finish's proof riding the record's
    top-level ``proof_ref`` as the wrapper writes it."""
    raw_worker = record.get("worker")
    if not isinstance(raw_worker, dict) or not raw_worker.get("worker_id"):
        raise EmissionRefused(
            "a nested emission record carries no worker record "
            "naming a worker_id — the record names no worker "
            "to derive")
    worker = _worker_from_dict(raw_worker)
    act = record.get("act")
    if act == "started":
        return worker.sub_contact, adapter.report_started(worker, now)
    if act == "finished":
        if worker.finished_at is None:
            # A finish's identity is its finished_at (the
            # adapter's stated form above): without one the
            # record cannot key, and no stamp is invented.
            raise EmissionRefused(
                "a finished emission whose worker record carries "
                "no finished_at — a finish's identity is its "
                "finished_at, and no stamp is invented for it")
        return worker.sub_contact, adapter.report_finished(
            worker, now, proof_ref=str(record.get("proof_ref", "")))
    if act in ("flag-stopped", "flag-cleared"):
        return worker.sub_contact, _derive_flag(
            adapter, worker, act, record.get("flag"),
            record.get("at"), now)
    raise EmissionRefused(
        f"the nested record's act reads {act!r} — the wrapper's "
        "acts are started, finished and the two flag acts, and "
        "no other act derives")


def _derive_flag(adapter: "RuntimeAdapter", worker: WorkerRecord,
                 act: str, flag, at, now: float):
    """One flag record through the reported seam (#1693) — the
    conversion both emission shapes derive through: the stop's
    species, act and tree, or the clearance's form, validated
    here in the envelope's own grammar. A record missing its
    moment or its form's fields is refused in plain words
    (:class:`EmissionRefused`): a flag act never derives
    half-formed, and never skips silently."""
    if not isinstance(flag, dict):
        raise EmissionRefused(
            "a flag emission carries no flag record — the stop's "
            "species, act and tree, or the clearance's form, ride "
            "it, and a flag act without them states nothing")
    try:
        stamp = float(at)
    except (TypeError, ValueError):
        raise EmissionRefused(
            "a flag emission carries no moment — a flag act's "
            "identity is its moment, and no stamp is invented "
            "for it") from None
    if act == "flag-stopped":
        species = str(flag.get("species") or "")
        if species not in FLAG_SPECIES:
            raise EmissionRefused(
                "a flag-stopped emission states the flag's "
                "species — one of "
                + ", ".join(FLAG_SPECIES)
                + f"; this one states {species!r}")
        act_blocked = str(flag.get("act_blocked") or "")
        if not act_blocked.strip():
            raise EmissionRefused(
                "a flag-stopped emission names the act the flag "
                "blocked; this one names none")
        tree = str(flag.get("tree") or "")
        if not tree.strip():
            raise EmissionRefused(
                "a flag-stopped emission names the tree the seat "
                "stood in; this one names none")
        return adapter.report_flag_stopped(
            worker, now, species=species, act_blocked=act_blocked,
            tree=tree, at=stamp)
    clearance = str(flag.get("clearance") or "")
    if clearance not in FLAG_CLEARANCES:
        raise EmissionRefused(
            "a flag-cleared emission states the clearance's "
            "form — one of " + ", ".join(FLAG_CLEARANCES)
            + f"; this one states {clearance!r}")
    return adapter.report_flag_cleared(
        worker, now, clearance=clearance, at=stamp)


def _started_refs(worker: WorkerRecord) -> dict:
    """A started event's refs: the work's anchor and its
    parent, and — where the record states it — the worker's
    read-only standing (#1453), carried as a ref so the
    pool-staffing comparison reads the class from the fold
    the way it reads the gpu lane's job ids."""
    refs = {"issue_ref": worker.issue_ref, "parent": worker.parent}
    if worker.readonly:
        refs["readonly"] = True
    return refs


def _started_key(worker: WorkerRecord) -> str:
    return f"runtime:{worker.worker_id}:started:{worker.started_at:.3f}"


def _finished_key(worker: WorkerRecord, stamp: float) -> str:
    return f"runtime:{worker.worker_id}:finished:{stamp:.3f}"


def _missed_key(worker: WorkerRecord) -> str:
    return f"runtime:{worker.worker_id}:heartbeat_missed:{worker.last_heartbeat:.3f}"


def _flag_stopped_key(worker: WorkerRecord, stamp: float) -> str:
    return f"runtime:{worker.worker_id}:flag_stopped:{stamp:.3f}"


def _flag_cleared_key(worker: WorkerRecord, stamp: float) -> str:
    return f"runtime:{worker.worker_id}:flag_cleared:{stamp:.3f}"


class CommandRuntimeSource:
    """The live runtime source: runs the deployment's configured
    command and reads its JSON worker list (``{"workers": [...]}``).
    The argv is configuration — this module hard-codes no host, no
    path, no store (§3.3's cross-check, in CommandQueueSource's
    shape)."""

    def __init__(self, argv: list[str]):
        self.argv = argv

    def workers(self) -> list[WorkerRecord]:
        proc = subprocess.run(self.argv, capture_output=True, text=True, check=True)
        payload = json.loads(proc.stdout)
        return [_worker_from_dict(raw) for raw in payload.get("workers", [])]


class RuntimeAdapter:
    """Worker lifecycle (§3.3): reported emissions from the
    dispatch/finish wrappers, cross-checked by the observed poll
    over the runtime source. The adapter of record for the
    runtime; the spine's interim deriver in ``adapters.py``
    retires onto this module."""

    name = "runtime"

    def __init__(self, source=None, *, sink=None, emissions_path=None):
        self.source = source
        self.sink = sink
        self.emissions_path = emissions_path
        self.intake_errors = 0
        self.intake_ignored = 0
        self._baseline = False
        self._seen: dict[str, WorkerRecord] = {}
        self._derived: set[str] = set()
        self._finish_derived: set[str] = set()
        self._missed: set[tuple[str, float]] = set()
        self._emission_offset: int | None = None

    # -- the reported seam: the wrappers' derivers ----------------

    def report_started(self, worker: WorkerRecord, now: float):
        event = make_event(
            "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="reported",
            source_key=_started_key(worker),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs=_started_refs(worker),
            summary=f"Worker {worker.worker_id} started ({worker.issue_ref})",
            line=worker.line,
            label=worker.label,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    def report_finished(self, worker: WorkerRecord, now: float, proof_ref: str = ""):
        stamp = worker.finished_at or now
        event = make_event(
            "worker.finished", occurred_at=stamp, observed_at=now, provenance="reported",
            source_key=_finished_key(worker, stamp),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": proof_ref, "parent": worker.parent},
            summary=f"Worker {worker.worker_id} finished",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        self._finish_derived.add(worker.worker_id)
        return event

    def report_flag_stopped(self, worker: WorkerRecord, now: float, *,
                            species: str, act_blocked: str, tree: str,
                            at: float):
        """The flag stop (#1693), reported by the surface that
        saw it, in the act: the seat, the tree, the act the
        flag blocked and the flag's species — the notice's
        existence and species, never its text or the flagged
        content, which no field of the event carries."""
        event = make_event(
            "worker.flag_stopped", occurred_at=at, observed_at=now, provenance="reported",
            source_key=_flag_stopped_key(worker, at),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "parent": worker.parent,
                  "species": species, "act_blocked": act_blocked,
                  "tree": tree},
            summary=f"Worker {worker.worker_id} stopped on a flag ({species})",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    def report_flag_cleared(self, worker: WorkerRecord, now: float, *,
                            clearance: str, at: float):
        """The stop's clearance (#1693): the closing event in
        the same vocabulary — the seat and the clearance's
        form (the Author's word, a re-seating, the review's
        pass), and nothing the flag was about."""
        event = make_event(
            "worker.flag_cleared", occurred_at=at, observed_at=now, provenance="reported",
            source_key=_flag_cleared_key(worker, at),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "parent": worker.parent,
                  "clearance": clearance},
            summary=f"Worker {worker.worker_id} flag stop cleared ({clearance})",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    # -- the reported intake: the wrappers' emission log ----------

    def _poll_emissions(self, now: float) -> list:
        events = []
        path = Path(self.emissions_path)
        if not path.is_file():
            if self._emission_offset is None:
                self._emission_offset = 0
            return events
        data = path.read_bytes()
        if self._emission_offset is None:
            # Baseline: history is not re-reported.
            self._emission_offset = len(data)
            return events
        chunk = data[self._emission_offset:]
        last_newline = chunk.rfind(b"\n")
        if last_newline < 0:
            return events  # a writer mid-append; the partial line waits
        complete = chunk[: last_newline + 1]
        self._emission_offset += len(complete)
        for raw_line in complete.decode("utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            event = self._event_from_emission(line, now)
            if event is not None:
                events.append(event)
        return events

    def _event_from_emission(self, line: str, now: float):
        try:
            payload = json.loads(line)
            act = payload["act"]
            worker = _worker_from_dict(payload["worker"])
            if not worker.worker_id:
                raise ValueError("emission carries no worker_id")
        except Exception:
            self.intake_errors += 1
            return None
        if act == "started":
            return self.report_started(worker, now)
        if act == "finished":
            if worker.finished_at is None:
                # A finish's identity is its finished_at; without
                # one the line cannot key, and no stamp is invented.
                self.intake_errors += 1
                return None
            return self.report_finished(worker, now, proof_ref=str(payload.get("proof_ref", "")))
        if act in ("flag-stopped", "flag-cleared"):
            # A flag act that cannot derive is an intake error
            # (#1693), never an ignored line: the stop it
            # carried is exactly the signal this chain exists
            # not to lose.
            try:
                return _derive_flag(
                    self, worker, act, payload.get("flag"),
                    payload.get("at"), now)
            except EmissionRefused:
                self.intake_errors += 1
                return None
        self.intake_ignored += 1
        return None

    # -- the observed cross-check ---------------------------------

    def _observed_started(self, worker: WorkerRecord, now: float):
        event = make_event(
            "worker.started", occurred_at=worker.started_at, observed_at=now, provenance="observed",
            source_key=_started_key(worker),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs=_started_refs(worker),
            summary=f"Worker {worker.worker_id} started (observed)",
            line=worker.line,
            label=worker.label,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    def _observed_finished(self, worker: WorkerRecord, now: float):
        stamp = worker.finished_at if worker.finished_at is not None else now
        event = make_event(
            "worker.finished", occurred_at=stamp, observed_at=now, provenance="observed",
            source_key=_finished_key(worker, stamp),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs={"issue_ref": worker.issue_ref, "proof_ref": "", "parent": worker.parent},
            summary=f"Worker {worker.worker_id} finished (observed)",
            line=worker.line,
            phase=worker.phase,
            door=worker.door,
        )
        self._derived.add(event.dedupe_key)
        return event

    def _heartbeat_missed(self, worker: WorkerRecord, now: float, *, absent: bool):
        refs = {"issue_ref": worker.issue_ref, "last_heartbeat": worker.last_heartbeat,
                "parent": worker.parent}
        if absent:
            refs["absent"] = True
        event = make_event(
            "worker.heartbeat_missed", occurred_at=worker.last_heartbeat + worker.heartbeat_interval,
            observed_at=now, provenance="observed",
            source_key=_missed_key(worker),
            source_record=worker.record_dict(), ingress=self.name,
            sub_contact=worker.sub_contact, worker=worker.worker_id,
            refs=refs,
            summary=f"Worker {worker.worker_id} heartbeat lost",
        )
        self._missed.add((worker.worker_id, worker.last_heartbeat))
        self._derived.add(event.dedupe_key)
        return event

    def _poll_observed(self, now: float) -> list:
        events = []
        if self.source is None:
            return events
        first = not self._baseline
        present: set[str] = set()
        for worker in self.source.workers():
            present.add(worker.worker_id)
            prev = self._seen.get(worker.worker_id)
            if first:
                self._seen[worker.worker_id] = _snapshot(worker)
                continue
            if worker.state == "finished":
                if prev is None and f"worker.started|{_started_key(worker)}" not in self._derived:
                    events.append(self._observed_started(worker, now))
                events.extend(self._derive_finish(worker, now))
            elif worker.state == "running":
                if prev is None and f"worker.started|{_started_key(worker)}" not in self._derived:
                    events.append(self._observed_started(worker, now))
                if now - worker.last_heartbeat > worker.heartbeat_interval:
                    if (worker.worker_id, worker.last_heartbeat) not in self._missed:
                        events.append(self._heartbeat_missed(worker, now, absent=False))
            self._seen[worker.worker_id] = _snapshot(worker)
        if not first:
            for worker_id, retained in list(self._seen.items()):
                if worker_id in present:
                    continue
                if retained.state == "finished":
                    del self._seen[worker_id]  # its finish stands derived; prune
                    continue
                if now - retained.last_heartbeat > retained.heartbeat_interval:
                    if (worker_id, retained.last_heartbeat) not in self._missed:
                        events.append(self._heartbeat_missed(retained, now, absent=True))
        self._baseline = True
        return events

    def _derive_finish(self, worker: WorkerRecord, now: float):
        """The observed finish, or nothing when either path has
        already derived this worker's finish. (The catch-up start
        is the caller's, separately: a first-seen-finished worker's
        start derives even when its finish arrived reported.) A
        finish derives once, by whichever path reaches it first:
        the derived set is keyed by the finish's stamp when the
        record carries one, and by worker alone when it does not
        (the stamp is then the first seeing poll's, and only the
        scaffolding can keep it singular)."""
        if worker.worker_id in self._finish_derived:
            return []
        stamp = worker.finished_at if worker.finished_at is not None else now
        if f"worker.finished|{_finished_key(worker, stamp)}" in self._derived:
            self._finish_derived.add(worker.worker_id)
            return []
        event = self._observed_finished(worker, now)
        self._finish_derived.add(worker.worker_id)
        return [event]

    # -- the poll --------------------------------------------------

    def poll(self, now: float) -> list:
        events = []
        if self.emissions_path is not None:
            events.extend(self._poll_emissions(now))
        events.extend(self._poll_observed(now))
        events.sort(key=lambda e: (e.occurred_at, _TYPE_ORDER.get(e.type, 9)))
        if self.sink is not None:
            for event in events:
                self.sink.append(event)
        return events
