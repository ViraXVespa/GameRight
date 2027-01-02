from __future__ import annotations
import json


def _decode_refs(value) -> dict:
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except ValueError:
            return {}
    return {}


class DomainServeReads:
    def read_wake_entries(self, consumer: str,
                          after_id: int = 0) -> list:
        """One desk's wake set, from the read layer's
        own query (domainread.read_wake_entries,
        GR #2928): the wake route's per-reader form —
        the set a wake hook consumes, read in its own
        terms, never composed into the whole standing
        state for the reader to slice."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_wake_entries(
                db, consumer, after_id)
        finally:
            db.close()

    def read_page_state(self) -> dict:
        """The page's state, from the read layer's
        bindings alone (domainread.read_page_state,
        GR #2776): the views the page's pictures
        bind, read at the read's moment — no
        composed document stands between the layer
        and the page."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_page_state(db)
        finally:
            db.close()

    def identity_asset(self, subject: str, kind: str):
        """One identity asset's standing bytes (GR
        #3074, the page phase's serving leg): the
        record's standing row for the subject and
        kind, its digest verified against the bytes
        in this act — a consumer serves what the
        record gathered, verified against the digest
        before it serves, as the read's own statement
        carries it. Returns the row (media_type,
        body, source, digest, fetched_at) or None
        where no asset stands; a digest that does
        not verify raises, and the route refuses by
        name rather than serve unverified bytes."""
        import hashlib

        from .. import domainread

        db = self._connect()
        try:
            rows = domainread.read_identity_assets(db)
        finally:
            db.close()
        for row in rows:
            if row["subject"] == subject and row["kind"] == kind:
                if hashlib.sha256(row["body"]).hexdigest() \
                        != row["digest"]:
                    raise ValueError(
                        f"the identity asset for {subject} "
                        f"({kind}) does not verify against "
                        f"its recorded digest — the route "
                        f"serves nothing unverified")
                return row
        return None

    def layer_marks(self):
        """The layer's privacy marks record (GR
        #2580), read at the read's moment through
        the read layer (domainread.read_layer_marks):
        the (marks, read_at) pair, or None where no
        record stands. The public leg censors under
        the layer's record, as the retired composer
        did at compose time — the censorship is the
        layer's, never this serve's own standing."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_layer_marks(db)
        finally:
            db.close()

    def state_generation(self) -> str | None:
        """The layer's latest movement moment alone, from
        the read layer alone (domainread.read_generation)
        — the conditional read's check (GR #2420, slice 1),
        answered without fetching the state answer. Since
        Step 6e (GR #2993) the token is the movement
        moment's text, not a composition counter."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_generation(db)
        finally:
            db.close()

    def read_series(self, now: float) -> dict:
        """The samples series for one state answer, from
        the read layer alone (domainread.read_series) —
        the sibling read that rides the answer beside
        the composed document, never inside it. A failed
        series read never fails the state read: the
        answer carries the window's empty frame, and the
        surface reads the absence as it stands."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_series(db, now)
        except Exception:
            return {"t0": (now - 600.0) * 1000.0,
                    "t1": now * 1000.0, "pts": []}
        finally:
            db.close()

    def livestream_open_since(self):
        """The open livestream period's start, derived
        from the record at the asking (GR #3212, design
        statement 118) — or None where no period stands
        open. The conditional read's guard reads it
        beside the generation: the validator versions
        the prepared document, not the mode's standing,
        so a read the record carries the mode for is
        never answered not-modified out of the
        document's tag."""
        from .. import domainread

        db = self._connect()
        try:
            period = domainread.read_open_livestream_period(db)
            return period["started_at"] if period else None
        finally:
            db.close()

    def read_texts(self) -> list[dict] | None:
        """The author's-ingress texts for one state
        answer (GR #2422, slice C; the mode re-derived
        from the record, GR #3212): the route's stored
        gists at or after the open livestream period's
        start, read through the route's own display
        read (domainingress.display_texts) with the
        period derived from the record at the asking
        (domainread.read_open_livestream_period) —
        nothing stated by the reader, nothing stored
        as a mode anywhere. Like the series, the texts
        ride the answer beside the composed document,
        never inside it: the prepared state is composed
        without the mode, and the mode stands on the
        record alone. Off means absent: with no period
        standing open the read returns None, and the
        answer carries no member in its place. A failed
        texts read fails the read that asked for it,
        named at the serve: where a period stands open
        the texts are the answer's substance, not a
        decoration the answer can silently lose."""
        from .. import domainread, domainingress

        db = self._connect()
        try:
            period = domainread.read_open_livestream_period(db)
            if period is None:
                return None
            return domainingress.display_texts(
                db, livestream_since=period["started_at"])
        finally:
            db.close()

    def read_replay_index(self, start, end) -> dict:
        """The replay's window index, from the read
        layer alone (domainread.read_replay_index,
        GR #3216): the window's change moments and
        its frame — the reach, the periods, the
        direction supply's standing, the absences —
        derived at the asking from the twins and the
        flow record, nothing stored."""
        from .. import domainread

        db = self._connect()
        try:
            return domainread.read_replay_index(db, start, end)
        finally:
            db.close()

    def read_replay_state(self, moment) -> dict:
        """The page's state as it stood at one past
        moment, from the read layer alone
        (domainread.read_replay_state, GR #3216):
        the as-of document in the standing answer's
        shape, with the sibling series read asked at
        the moment beside it, as the live answer
        carries its own — the samples standing in
        the moment's window, read through the
        standing series read with its now stated as
        the moment. A failed series read never fails
        the frame: the answer carries the window's
        empty frame."""
        from .. import domainread

        db = self._connect()
        try:
            answer = domainread.read_replay_state(db, moment)
            try:
                answer["series"] = domainread.read_series(
                    db, moment.timestamp())
            except Exception:
                epoch = moment.timestamp()
                answer["series"] = {
                    "t0": (epoch - 600.0) * 1000.0,
                    "t1": epoch * 1000.0, "pts": []}
            return answer
        finally:
            db.close()

    def read_replay_texts(self, moment) -> list:
        """The author's-ingress texts for one replay
        frame (GR #3216): the route's stored gists
        standing at or before the moment whose own
        moments fall inside a recorded livestream
        period, through the route's own replay read
        (domainingress.replay_texts) — the periods
        judged from the record inside the read, a
        text outside every period excluded at every
        moment. The caller joins the member only
        where the frame's moment stands inside a
        period, as the live leg joins its texts only
        while a period stands open."""
        from .. import domainingress

        db = self._connect()
        try:
            return domainingress.replay_texts(db, at=moment)
        finally:
            db.close()

    def pr_verdict(self, owner: str, name: str, number: int) -> dict:
        from .. import domainread

        db = self._connect()
        try:
            answer = domainread.pr_verdict(db, owner, name, number)
        finally:
            db.close()
        answer = self._cure_stale_verdict(owner, name, number, answer)
        answer = self._cure_lagging_verdict(owner, name, number, answer)
        return self._cure_unstated_reasons(owner, name, number, answer)

    def _cure_unstated_reasons(self, owner: str, name: str,
                               number: int, answer: dict) -> dict:
        """The fail reason's cure (GR #2864), standing
        in the layer at the serve beside the staleness
        and lag cures: where the composed verdict stands
        red and a failing run's fact states no reason —
        the webhook carriage lands a run's name, state,
        and conclusion, never the words its job stated
        on it — the layer reads that run's annotations
        live once, through the standing live source,
        derives the reason from them by the core
        derivation the file form judges with (one
        derivation, both forms agree by construction),
        and lands it on the run's standing fact as a
        derived entry, then composes the verdict again
        from the cured record. The cure fires once per
        failing run: the landed reason stands on the
        fact, so the next reader composes from the
        record as it stands. A failed live read, a run
        naming no id, a run whose annotations state no
        failure, and a landing that finds the reason
        already stated each leave the composed verdict
        untouched — the cure degrades to the record's
        own word, never to a fabricated one. The seat's
        route does not change: serve first, as before."""
        from gameright.core.statusprverify.reasons import (
            _reason_from_run,
        )
        from gameright.core.watchverdict import GREEN_CONCLUSIONS
        from ..github_live import GhCliSource

        if answer.get("state") != "red":
            return answer
        failing = set(answer.get("failing") or [])
        targets = [
            run for run in answer.get("checks") or []
            if run.get("name") in failing
            and run.get("state") == "completed"
            and run.get("conclusion") not in GREEN_CONCLUSIONS
            and run.get("run_id") is not None
            and not str(run.get("reason") or "").strip()
        ]
        if not targets:
            return answer
        repo = f"{owner}/{name}"
        source = GhCliSource()
        landed_names: list[str] = []
        for run in targets:
            annotations = source.annotations_for(
                repo, run["run_id"])
            if annotations is None:
                continue
            reason = _reason_from_run(
                {"annotations": annotations})
            if not reason:
                continue
            with self._write_lock:
                landed = self._writer.land_derived_check_reason(
                    repo, number, run["name"], run.get("suite"),
                    reason)
            if landed:
                landed_names.append(run["name"])
        if not landed_names:
            return answer
        from .. import domainread

        db = self._connect()
        try:
            cured = domainread.pr_verdict(db, owner, name, number)
        finally:
            db.close()
        cured = self._cure_stale_verdict(owner, name, number, cured)
        cured["lines"] = [
            *cured["lines"],
            "PR verify: "
            f"{', '.join(landed_names)} stood red in the "
            "record with no reason stated — the layer "
            "read the run's annotations live once and "
            "landed the reason its job stated on it as "
            "a derived entry (GR #2864); this verdict "
            "composes from the cured record.",
        ]
        return cured

    def _cure_lagging_verdict(self, owner: str, name: str,
                              number: int, answer: dict) -> dict:
        """The verdict lag's cure (GR #2535), standing
        in the layer at the serve beside the staleness
        cure: where the composed verdict cannot settle
        because the pull request's own carriage lags —
        its row names no head past the lag bound
        (600 seconds from the row's first standing
        movement), its row does not stand at all, or
        its verdict stands settled green while its row
        still reads open past the bound from the
        settlement — the layer re-reads that one pull
        request live once, through the standing live
        route, and lands the record as a derived
        record on the row, then composes the verdict
        again from the cured record. The cure fires
        once per lag: the landed record carries the
        head and the state as they stand, so the next
        reader composes from the record as it stands.
        A failed live read, or a row that cured itself
        meanwhile, leaves the composed verdict
        untouched — the cure degrades to the record's
        own word, never to a fabricated one. The
        seat's route does not change: serve first, as
        before."""
        import time

        from .. import domainread

        lag = ""
        if answer.get("state") == "unknown" \
                and "pr_state" not in answer:
            # No bound can stand on an absent row: the
            # read itself is the asking, and the live
            # read either lands the row or confirms
            # the absence.
            lag = "no row stands in the read layer for it"
        elif answer.get("state") == "unknown" \
                and not answer.get("head"):
            if not domainread.headless_stale(
                    answer.get("checks") or [],
                    answer.get("opened_at"),
                    answer.get("updated_at"), time.time()):
                return answer
            lag = ("its row names no head past the lag "
                   "bound (10 minutes) from the row's "
                   "first standing movement")
        elif answer.get("state") == "green" \
                and answer.get("pr_state") == "open":
            if not domainread.state_stale(
                    answer.get("checks") or [], time.time()):
                return answer
            lag = ("its verdict stands settled green "
                   "while its row still reads open past "
                   "the lag bound (10 minutes) from the "
                   "settlement")
        else:
            return answer
        from ..github_live import GhCliSource

        record = GhCliSource().pull_for(f"{owner}/{name}", number)
        if record is None:
            return answer
        with self._write_lock:
            landed = self._writer.land_derived_pull(
                f"{owner}/{name}", number, record, time.time())
        if not landed:
            return answer
        db = self._connect()
        try:
            cured = domainread.pr_verdict(db, owner, name, number)
        finally:
            db.close()
        cured = self._cure_stale_verdict(owner, name, number, cured)
        cured["lines"] = [
            *cured["lines"],
            "PR verify: "
            f"{owner}/{name}#{number}'s verdict could "
            f"not settle from the record — {lag} — so "
            "the layer re-read the pull request live "
            "once and landed the record as a derived "
            "record (GR #2535); this verdict composes "
            "from the cured record.",
        ]
        return cured

    def _cure_stale_verdict(self, owner: str, name: str,
                            number: int, answer: dict) -> dict:
        """The staleness cure (GR #2446), standing in
        the layer at the serve: where the composed
        verdict waits on a check the record has carried
        unsettled past the bound while its siblings
        stand settled, the layer re-reads that head
        live once — through the standing live-checks
        route — and journals the result as derived
        entries on the PR's row, then composes the
        verdict again from the cured record. The cure
        fires once per stale entry: the derived entry
        stands stamped at the re-read, so the next
        reader inside the bound composes from the
        record as it stands. A failed live read, a head
        turned over, or a run the re-read no longer
        names leaves the composed verdict untouched —
        the cure degrades to the record's own word,
        never to a fabricated one. The seat's route
        does not change: serve first, as before."""
        import time

        from .. import domainread

        if answer.get("state") != "unsettled":
            return answer
        stale = domainread.stale_pending(
            answer.get("checks") or [], time.time())
        if not stale:
            return answer
        head = str(answer.get("head") or "")
        if not head:
            return answer
        from ..github_live import GhCliSource

        read = GhCliSource().checks_for(f"{owner}/{name}", head)
        if read is None:
            return answer
        runs, _suites = read
        fresh = [run for run in runs if run.get("name") in stale]
        if not fresh:
            return answer
        with self._write_lock:
            landed = self._writer.land_derived_checks(
                f"{owner}/{name}", number, fresh, head, time.time())
        if not landed:
            return answer
        db = self._connect()
        try:
            cured = domainread.pr_verdict(db, owner, name, number)
        finally:
            db.close()
        cured["lines"] = [
            *cured["lines"],
            "PR verify: "
            f"{', '.join(stale)} stood unsettled in the "
            "record past the staleness bound (10 minutes) "
            "while its sibling checks stood settled — "
            "the layer re-read the head live once and "
            "journaled the result as a derived entry "
            "(GR #2446); this verdict composes from the "
            "cured record.",
        ]
        return cured

    def claims(self) -> list[dict]:
        """The standing claims, composed from the read
        layer's issue standing: every claimed issue with
        its holder and its holder's desk — the derivation
        GR #1729 settled, read off the settled tables."""
        db = self._connect()
        try:
            rows = db.execute(
                "SELECT r.owner || '/' || r.name AS repo, i.number,"
                " i.claimed_by_name AS worker, w.desk_name AS desk,"
                " i.claimed_at"
                " FROM standing_issues i"
                " JOIN repositories r ON r.id = i.repository_id"
                " LEFT JOIN standing_workers w ON w.id = i.claimed_by"
                " WHERE i.is_claimed"
                " ORDER BY i.claimed_at").fetchall()
        finally:
            db.close()
        return [
            {"repo": repo, "number": number, "worker": worker,
             "desk": desk,
             "taken_at": claimed_at.timestamp() if claimed_at else None}
            for repo, number, worker, desk, claimed_at in rows
        ]

    def deliveries(self, desk: str | None) -> list[dict]:
        """The outbox rows standing undelivered, for one
        desk or every desk — the wake form's one question,
        on the domain deliveries table. Each row carries
        its sender (GR #2271, slice 1) where one stands —
        the surface that spoke, as its surfaces-table
        key; a sender-less row is the crossing's form.
        Each row carries its addressee (GR #2271,
        slice 2) where one stands — the enrolled surface
        or persona key the delivery addresses; an
        address-less row is the crossing's form. The
        argument may stand as an address itself, and in
        the instance grain (GR #2766) the two reads part:
        a surfaces-table key reads the instance's own
        pending set — the rows addressed to that key,
        a sibling instance's rows never standing in it —
        and a string standing as no key reads as a desk
        name, the desk's whole set, as it did before the
        address stood. Each row carries its ask
        whole (GR #2448): what the delivery asks its
        addressed surface to take up, or None in the
        notice form, a delivery that asks for
        nothing."""
        db = self._connect()
        try:
            if desk:
                resolved = db.execute(
                    "SELECT desk FROM surfaces WHERE key = %s",
                    (desk,)).fetchone()
                if resolved is not None:
                    rows = db.execute(
                        "SELECT id, desk, sender, addressee, kind,"
                        " summary, ask, refs, created_at"
                        " FROM deliveries WHERE addressee = %s"
                        " AND delivered_at IS NULL ORDER BY id",
                        (desk,)).fetchall()
                else:
                    rows = db.execute(
                        "SELECT id, desk, sender, addressee, kind,"
                        " summary, ask, refs, created_at"
                        " FROM deliveries WHERE desk = %s"
                        " AND delivered_at IS NULL ORDER BY id",
                        (desk,)).fetchall()
            else:
                rows = db.execute(
                    "SELECT id, desk, sender, addressee, kind,"
                    " summary, ask, refs, created_at"
                    " FROM deliveries WHERE delivered_at IS NULL"
                    " ORDER BY id").fetchall()
        finally:
            db.close()
        return [
            {"id": row_id, "desk": desk_name, "sender": sender,
             "addressee": addressee, "kind": kind,
             "summary": summary, "ask": ask, "refs": _decode_refs(refs),
             "created_at": created_at.timestamp() if created_at else None}
            for row_id, desk_name, sender, addressee, kind, summary,
            ask, refs, created_at in rows
        ]

    def ack_deliveries(self, ids: list[int], desk: str | None = None) -> int:
        """Mark outbox rows delivered — the wake form's
        acknowledgement, on the domain table, optionally
        scoped to one desk."""
        if not ids:
            return 0
        db = self._connect()
        try:
            if desk:
                marked = db.execute(
                    "UPDATE deliveries SET delivered_at = now()"
                    " WHERE id = ANY(%s) AND desk = %s"
                    " AND delivered_at IS NULL",
                    (list(ids), desk)).rowcount
            else:
                marked = db.execute(
                    "UPDATE deliveries SET delivered_at = now()"
                    " WHERE id = ANY(%s) AND delivered_at IS NULL",
                    (list(ids),)).rowcount
            db.commit()
            return int(marked)
        finally:
            db.close()

    def ack_deliveries_scoped(self, ids: list[int], *, desk: str,
                              addressee: str,
                              routed_pair: tuple = ()) -> int:
        """Mark outbox rows delivered, inside one
        helper's reach (GR #2795): the rows standing on
        the desk it works for, and the rows addressed
        to its own key — a row of another desk, however
        the ack names it, marks nothing. The scoped
        form stands beside the standing ack, which
        every surfaced without a relation still
        travels; the scope is the relation's, read by
        the handler from the registry.

        The routed kind stands outside the reach
        (GR #2846): where the handler names the
        acking surface's pairing, a row carrying an
        ask addressed to either side of the pair is
        the primary's to take up — work addressed
        to a co-orchestrator subject routes through
        its orchestrator in the write, and the
        subject's ack marks none of it, on whichever
        side of the pairing the row stands."""
        if not ids:
            return 0
        db = self._connect()
        try:
            if routed_pair:
                marked = db.execute(
                    "UPDATE deliveries SET delivered_at = now()"
                    " WHERE id = ANY(%s) AND delivered_at IS NULL"
                    " AND (desk = %s OR addressee = %s)"
                    " AND NOT (ask IS NOT NULL"
                    " AND addressee = ANY(%s))",
                    (list(ids), desk, addressee,
                     list(routed_pair))).rowcount
            else:
                marked = db.execute(
                    "UPDATE deliveries SET delivered_at = now()"
                    " WHERE id = ANY(%s) AND delivered_at IS NULL"
                    " AND (desk = %s OR addressee = %s)",
                    (list(ids), desk, addressee)).rowcount
            db.commit()
            return int(marked)
        finally:
            db.close()
