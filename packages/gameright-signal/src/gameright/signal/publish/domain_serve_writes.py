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
            writes = self._writer.github_webhook(
                event_name, payload, config=config)
            # The webhook producer's success stamps its census
            # row at the landing (GR #3008; the SQL Design
            # desk's ruling: the serve stamps, at the landing —
            # the stamp is census standing, not a receipt, and
            # the writer's trigger_firing keeps the receipts
            # rule). The stamp rides a landing: a delivery the
            # writer lands is the route's own proof it stands;
            # a delivery that lands nothing stamps nothing.
            # Without the stamp the row reads never-succeeded
            # against the journal era's refused receipts
            # forever.
            if writes:
                writes = writes + self._writer.trigger_firing(
                    "webhook", "delivered", "")
            return writes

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

    def note_access(self, surface: str, route: str,
                    detail: str = "") -> None:
        """One verified serve act's row in the access
        record (GR #2760): the route, the surface the
        serve verified at the act's gate, and — for a
        publication — the event type it carried.
        Best-effort at the act point, in the receipts
        rule's form: the record is a log, never a gate —
        the act it records stands whether or not its
        row lands."""
        try:
            with self._write_lock:
                self._writer.serve_access(surface, route, detail)
        except Exception:
            pass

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
                    # A job-less GPU event is refused at
                    # composition, named, writing nothing
                    # (GR #2482): the crossing form that
                    # composed the job from the event's own
                    # worker and flat refs (GR #2470) stood
                    # for the held outbox's flat population,
                    # and that population stands drained —
                    # every queue publishes its job in the
                    # nested form now. No row is composed
                    # from flat refs, and no empty kind is
                    # carried into the checked table; the
                    # answer names the refusal in the
                    # writer's standing form, beside
                    # resource.no_standing_row.
                    return ["resource.no_job"], []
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

    def write_delivery(self, kind: str, summary: str, refs: dict, *,
                       sender: str = "", ask: str = "",
                       addressee: str = "", reply_to=None) -> dict:
        """One delivery written through the serve (GR
        #2759): the signed write route's landing. The
        sender is the verified presentation's surface
        key, named by the handler from the presentation
        it verified — never a body field — and the row
        stands through the same ``write_delivery`` the
        direct form uses, its derivation unchanged (a
        reply's address read off the original row's
        sender, the enrollment resolutions in the
        write's own transaction). The write lands under
        the serve's write lock on its write connection,
        committed on success; a refusal rolls the
        transaction back whole, so no half-row stands.
        The answer carries the stood row in the read's
        form. Empty terms stand as the direct form's
        unnamed terms (None), in the write's own
        vocabulary."""
        from ..domainwrite.deliveries import write_delivery as _write

        with self._write_lock:
            try:
                row = _write(
                    self._write_db, kind, summary, refs,
                    sender=sender or None, ask=ask or None,
                    addressee=addressee or None,
                    reply_to=reply_to)
                self._write_db.commit()
            except Exception:
                self._write_db.rollback()
                raise
        (row_id, desk, row_kind, row_summary, row_refs,
         delivered_at, row_sender, row_ask, row_addressee) = row
        if isinstance(row_refs, str):
            import json

            row_refs = json.loads(row_refs or "{}")
        return {
            "id": row_id, "desk": desk, "kind": row_kind,
            "summary": row_summary, "refs": row_refs,
            "sender": row_sender, "ask": row_ask,
            "addressee": row_addressee,
            "delivered_at": delivered_at,
        }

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

    def write_host_sample(self, sample: dict) -> dict:
        """Land one remote host's load sample
        (GR #3040, leg 5): the payload the signed
        ``/host-samples`` route carries — the host,
        its boot stamp, the three load averages, the
        moment they were read — validated here, and
        landed through the series' own landing form
        (:func:`gameright.signal.hostsamples.land_sample`),
        which computes the standing workers count
        beside the database at the landing. A field
        standing absent or unparseable refuses the
        publication whole, in the write side's
        standing ValueError form."""
        from .. import hostsamples

        if not isinstance(sample, dict):
            raise ValueError("the body must be a JSON object")
        host = str(sample.get("host") or "").strip()
        boot = str(sample.get("boot") or "").strip()
        missing = [name for name, value in
                   (("host", host), ("boot", boot)) if not value]
        numbers = {}
        for name in ("load1", "load5", "load15", "sampled_at"):
            try:
                numbers[name] = float(sample[name])
            except (KeyError, TypeError, ValueError):
                missing.append(name)
        if missing:
            raise ValueError(
                "missing or unparseable field(s): "
                + ", ".join(missing)
                + " — a host sample carries host, boot,"
                " load1, load5, load15 and sampled_at")
        with self._write_lock:
            try:
                return hostsamples.land_sample(
                    self._write_db, host, boot,
                    (numbers["load1"], numbers["load5"],
                     numbers["load15"]),
                    numbers["sampled_at"])
            except Exception:
                self._write_db.rollback()
                raise
