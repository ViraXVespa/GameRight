from __future__ import annotations
from ..direction import direction_event
from ..sources import WorkerRecord
from .flags import EmissionRefused, _derive_flag
from .records import _worker_from_dict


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
    publishing identity (a deployment's naming, never
    this module's). A record in no standing shape raises
    :class:`EmissionRefused` with the reason in plain words.
    """
    if not isinstance(record, dict):
        raise EmissionRefused(
            "the record is not an object — it carries no shape "
            "the intake can read")
    if adapter is None:
        # Imported here so the derivation and the adapter can
        # live in separate pieces without an import cycle.
        from .adapter import RuntimeAdapter
        adapter = RuntimeAdapter()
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
            assignment_steps=record.get("assignment_steps", "") or "",
            assignment_routing=record.get(
                "assignment_routing", "") or "",
            readonly=bool(record.get("readonly")),
            agent_id=record.get("agent_id", "") or "",
            private=bool(record.get("private")),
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
                flag = {"clearance": record.get("clearance"),
                        "owner_word": record.get("owner_word")}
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
