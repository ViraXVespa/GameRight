from __future__ import annotations


class DomainServeWrites:
    def write_webhook(self, event_name: str, payload: dict,
                      config) -> list[str]:
        """One GitHub delivery, written through the domain
        write side. No journal append, no typed tabling:
        the delivery's whole standing is its domain rows.

        A push delivery is enriched before the write (GR
        #1883): the delivery names the design documents
        it moved and carries no file body, so the serve
        reads exactly those documents through the house's
        standing GitHub access — occasioned by the
        delivery, in its handling, never on a cadence —
        and hands their forms to the writer under the
        payload's ``documents``, to land in the
        delivery's own transaction. A read that cannot
        answer raises here, and the delivery's write is
        refused in the caller's standing form rather
        than half-landed."""
        if event_name == "push":
            payload = self._push_with_documents(payload)
        with self._write_lock:
            return self._writer.github_webhook(
                event_name, payload, config=config)

    def _push_with_documents(self, payload: dict) -> dict:
        from ..domaininit import GhCorpusFetcher
        from ..domainwrite import design_paths_changed

        landed, _removed = design_paths_changed(payload)
        if not landed:
            return payload
        repo = str((payload.get("repository") or {}).get(
            "full_name") or "")
        fetcher = self.document_fetcher or GhCorpusFetcher()
        documents = {}
        for path in landed:
            form = fetcher.fetch_document(repo, path)
            if form is None:
                # The delivery states the document moved;
                # the platform positively states it absent
                # at the pushed head. The writer lands
                # that as the row's removal, handed in
                # this form.
                documents[path] = {"removed": True}
            else:
                documents[path] = form
        return {**payload, "documents": documents}

    def write_refusal(self, name: str, detail: str) -> list[str]:
        """A refused delivery's receipt, in the receipts
        rule's domain form: the trigger-fire row the
        ``triggers`` standing derives its failures from."""
        with self._write_lock:
            return self._writer.trigger_firing(name, "refused", detail)

    def route_event(self, event: dict) -> tuple[list[str], list[str]]:
        """One surface publication, routed to its domain
        writer. Returns ``(writes, unmapped)`` — the writes
        performed, and the types that stand with no domain
        home (named in the class docstring)."""
        etype = str(event.get("type") or "")
        refs = event.get("refs") or {}
        with self._write_lock:
            writer = self._writer
            if etype.startswith("worker."):
                if etype == "worker.heartbeat_missed":
                    return writer.worker_event(
                        {**event, "type": "worker.died"}), []
                if etype in ("worker.started", "worker.finished",
                             "worker.departed", "worker.died",
                             "worker.flag_stopped", "worker.flag_cleared"):
                    return writer.worker_event(event), []
                return [], [etype]
            if etype.startswith("gpu."):
                kind = {
                    "gpu.job_queued": "queued",
                    "gpu.job_started": "started",
                    "gpu.job_finished": "finished",
                    "gpu.job_failed": "failed",
                    "gpu.job_repeating": "queued",
                }.get(etype)
                if kind is None:
                    return [], [etype]
                job = refs.get("job") or {}
                if not job:
                    # The crossing form (GR #2470): a
                    # job-less GPU event in the flat shape
                    # the queue adapter published before it
                    # carried the job — the held outbox
                    # population. The job is composed from
                    # the event's own worker and flat refs,
                    # so its row lands worker-keyed in its
                    # true chain instead of standing kind-
                    # and worker-empty. The form stands
                    # until that population stands drained,
                    # and is struck with it.
                    job = {
                        "feeder_entry": refs.get("feeder_entry") or "",
                        "kind": "",
                        "issue": refs.get("issue") or "",
                        "created_at": "",
                        "submitted_by": event.get("worker") or "",
                    }
                record = {
                    "submitted_by": job.get("submitted_by")
                    or job.get("feeder_entry") or "",
                    "class": job.get("kind") or "",
                    "issue": job.get("issue") or "",
                    "submitted_at": job.get("created_at") or "",
                    "started_at": event.get("occurred_at") or "",
                    "finished_at": event.get("occurred_at") or "",
                }
                return writer.resource_transition(
                    "gpu", record, kind,
                    reason=str(refs.get("reason") or "")), []
            if etype.startswith("heavy."):
                kind = {
                    "heavy.job_queued": "queued",
                    "heavy.job_started": "started",
                    "heavy.job_finished": "finished",
                    "heavy.job_failed": "failed",
                }.get(etype)
                if kind is None:
                    return [], [etype]
                job = refs.get("job") or {}
                record = {
                    "submitted_by": job.get("submitted_by") or "",
                    "class": job.get("kind") or "",
                    "issue": job.get("issue") or "",
                    "submitted_at": job.get("created_at") or "",
                    "started_at": event.get("occurred_at") or "",
                    "finished_at": event.get("occurred_at") or "",
                }
                return writer.resource_transition(
                    "heavy-cpu", record, kind,
                    reason=str(refs.get("reason") or "")), []
            if etype == "trigger.fired":
                return writer.trigger_firing(
                    str(refs.get("trigger") or ""),
                    str(refs.get("outcome") or ""),
                    str(refs.get("detail") or "")), []
            return [], [etype]

    def write_observations(self, items: list[dict], *,
                           default_desk: str = "", surface: str = "") -> dict:
        """Validate and land one or more surface observations
        through DomainSurfaceSink (stamping workers.alive and
        last_seen idempotently on source_key)."""
        from ..domainmonitor import DomainSurfaceSink
        from ..grokbotdriver import normalize_observation

        if not isinstance(items, list) or not items:
            raise ValueError("observations must be a non-empty list")
        events = [
            normalize_observation(item, default_desk=default_desk, surface=surface)
            for item in items
        ]
        accepted = 0
        duplicates = 0
        with self._write_lock:
            sink = DomainSurfaceSink(self._write_db)
            for event in events:
                if sink.append(event):
                    accepted += 1
                else:
                    duplicates += 1
        return {
            "accepted": accepted,
            "duplicates": duplicates,
            "total": len(events),
        }
