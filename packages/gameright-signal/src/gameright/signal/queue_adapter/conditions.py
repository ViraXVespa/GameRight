from __future__ import annotations
from ..envelope import Event, make_event
from ..queue_model import (
    HOST_TZ, PRODUCTIVE, UNCLASSIFIED, VERIFICATION, JobRecord,
    QueueConfig, QueueReadError, QueueSnapshot, ResultRecord,
    SECTIONS, StagedEntry, classify_job, epoch_of)
from .vocabulary import CHAIN_STALLED, INGRESS, TENANT_IDLE, TENANT_VERIFICATION_ONLY, _order_key, _short


class QueueConditions:
    @staticmethod
    def _idle_condition(snap) -> bool:
        return (not snap.running and not snap.pending
                and not any(e.standing for e in snap.staged.values()))

    def _watch_tenant(self, snap) -> JobRecord | None:
        """The resident verification watcher as the tenant, when
        its own record shows it holding the card (issue #1251):
        a live holder whose activity stands running or reviewing.
        A waiting watch holds nothing; a dead holder's record is
        no tenancy (the source judged the holder live host-side,
        pid and process start, as the watch's own status read
        does). The returned record is the watch in job shape for
        the one event form: its id names the watch and its case,
        its declared class is verification."""
        watch = snap.watch
        if not watch or not watch.get("live"):
            return None
        activity = watch.get("activity") or {}
        if activity.get("kind") not in ("running", "reviewing"):
            return None
        case = activity.get("case") or "smoke watch"
        return JobRecord(
            id=f"smoke-watch:{case}",
            title=activity.get("label") or f"smoke watch: {case}",
            submitted_by="smoke-watch", kind="watch",
            created_at=activity.get("since"),
            raw={"job_class": VERIFICATION,
                 "watch_case": case,
                 "watch_since": activity.get("since"),
                 "watch_activity": activity.get("kind")})

    def _verification_condition(self, snap):
        """(tenant job, waiting job) while the tenant runs
        verification and productive work waits, else None. The
        tenant is a queue job running verification, or — when no
        queue job is the tenant — the resident watch holding the
        card by its own record (issue #1251)."""
        tenant = next((j for j in snap.running.values()
                       if classify_job(j, self._config) == VERIFICATION),
                      None)
        if tenant is None:
            tenant = self._watch_tenant(snap)
        if tenant is None:
            return None
        waiting = [e.as_job() for e in snap.staged.values() if e.standing]
        waiting += list(snap.pending.values())
        for job in waiting:
            if classify_job(job, self._config) == PRODUCTIVE:
                return tenant, job
        return None

    @staticmethod
    def _chain_episode(entry: StagedEntry) -> str:
        return f"{entry.id}@{entry.staged_at}"

    def _condition_alive(self, snap, entry: StagedEntry) -> bool:
        """A chain entry's release condition stands unmet on a
        LIVE predecessor (the feeder's hold, read in miniature
        from the snapshot): the named entry still staged, or
        dispatched with its job standing/running in either lane
        and no terminal record; the named job standing/running
        in either lane. Terminal, withdrawn, or nowhere is dead
        — no shelter."""
        raw = entry.raw
        after_entry = raw.get("after_entry")
        if after_entry is not None:
            pred = snap.staged.get(after_entry)
            if pred is None:
                return False
            if pred.status == "staged":
                return True
            if pred.status != "dispatched":
                return False
            job_id = pred.raw.get("dispatched_job_id") or pred.job_id
            if not job_id or job_id in snap.done:
                return False
            return (job_id in snap.pending or job_id in snap.running
                    or job_id in snap.pending_cpu
                    or job_id in snap.running_cpu)
        after_job = raw.get("after_job")
        if after_job is not None:
            if after_job in snap.done:
                return False
            return (after_job in snap.pending or after_job in snap.running
                    or after_job in snap.pending_cpu
                    or after_job in snap.running_cpu)
        return False

    def _chain_stall(self, snap, entry: StagedEntry):
        """(declaration, waiting_seconds) when this entry stands
        stalled under the chain rule, else None: standing
        (staged, not dispatched), on a route the snapshot's
        record declares, past the declaration's window, and not
        sheltered by a live release condition."""
        if not entry.standing or not entry.route:
            return None
        decl = snap.chain_routes.get(entry.route)
        if decl is None:
            return None
        window = decl.get("window_minutes")
        if not isinstance(window, (int, float)) or isinstance(window, bool) \
                or window <= 0:
            return None
        staged_epoch = epoch_of(entry.staged_at, snap.taken_at)
        waiting = snap.taken_at - staged_epoch
        if waiting < window * 60:
            return None
        if self._condition_alive(snap, entry):
            return None
        return decl, waiting

    def _condition_events(self, snap) -> list[Event]:
        events = []
        idle = self._idle_condition(snap)
        if idle and not self._idle:
            owner = self._config.staging_owner or None
            events.append(make_event(
                TENANT_IDLE, occurred_at=snap.taken_at,
                observed_at=snap.taken_at, provenance="observed",
                source_key=f"gpu-queue:tenant:idle:{snap.taken_at:.3f}",
                source_record={"condition": "tenant_idle",
                               "taken_at": snap.taken_at},
                ingress=INGRESS,
                sub_contact=self._config.sub_contacts.get(
                    self._config.queue_repo, ""),
                repo=self._config.queue_repo,
                refs={"staged_next": None,
                      "staging_owner": owner},
                summary="GPU tenant idle: no job running, none "
                        "pending, none staged"
                        + (f" Staging owner: {owner}."
                           if owner else "")))
        self._idle = idle
        condition = self._verification_condition(snap)
        if condition is not None and not self._verification_only:
            tenant, waiting = condition
            refs = {"tenant_job": tenant.id,
                    "tenant_source": ("smoke-watch"
                                      if tenant.kind == "watch"
                                      else "queue"),
                    "waiting_job": waiting.id,
                    "waiting_issue": waiting.issue}
            if tenant.kind == "watch":
                refs["watch_case"] = tenant.raw.get("watch_case")
                refs["watch_since"] = tenant.raw.get("watch_since")
                summary = (f"GPU tenant busy only with verification "
                           f"(the resident smoke watch: "
                           f"{tenant.raw.get('watch_case')}) while "
                           f"productive work waits "
                           f"({waiting.issue or waiting.id})")
            else:
                summary = (f"GPU tenant busy only with verification "
                           f"({_short(tenant.title, 50)}) while "
                           f"productive work waits "
                           f"({waiting.issue or waiting.id})")
            events.append(self._event(
                TENANT_VERIFICATION_ONLY, snap, tenant,
                occurred_at=snap.taken_at,
                source_key=f"gpu-queue:tenant:verification-only:"
                           f"{tenant.id}:{waiting.id}:"
                           f"{snap.taken_at:.3f}",
                refs=refs,
                summary=summary))
        self._verification_only = condition is not None
        for entry in sorted(snap.staged.values(), key=_order_key):
            stall = self._chain_stall(snap, entry)
            if stall is None:
                continue
            episode = self._chain_episode(entry)
            if episode in self._chain_stalled:
                continue
            self._chain_stalled.add(episode)
            decl, waiting = stall
            window = decl.get("window_minutes")
            crossed = epoch_of(entry.staged_at, snap.taken_at) \
                + float(window) * 60
            events.append(self._event(
                CHAIN_STALLED, snap, entry.as_job(),
                occurred_at=crossed,
                source_key=f"gpu-queue:entry:{entry.id}:chain-stalled:"
                           f"{entry.staged_at}",
                refs={"route": entry.route,
                      "window_minutes": window,
                      "waiting_minutes": round(waiting / 60, 1),
                      "entry_class": entry.class_effective,
                      "queue_surface": self._config.staged_surface},
                summary=f"GPU chain entry stalled: "
                        f"{_short(entry.title)} has stood staged "
                        f"{round(waiting / 60)} min on declared route "
                        f"{entry.route} without running "
                        f"(window {window} min)"))
        return events
