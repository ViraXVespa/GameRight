from __future__ import annotations

"""- ``worker.finished`` closes the worker's standing and
  its open Job (the moment and the outcome stamped
  together, as the schema's CHECK requires; the proof
  the event carries rides the row); where no Job stands
  open — the start opened none, because its issue stood
  untracked at the start or the row stood by another
  path — the finish writes the record whole in its own
  transaction (GR #2135), so a finish records its
  engagement even where the opening act could not:
  the item from the finish's own refs, else from the
  worker's standing ``current_item`` in ref form; the
  span's opening from the worker's twin; the desk and
  door the finish event carries, or the schema's empty
  form where it carries neither. No record stands
  where the finish names no resolvable item (the Job's
  item is a foreign key, not a string), and none for a
  row the finish itself minted — a finish for a
  never-started worker is the noticing's specimen
  (GR #1822), not an engagement. And it clears every
  claim the worker holds — the automated table clear at
  the claim layer (GR #1823): the claim pair clears on
  each held issue row in the finish's own transaction,
  the declaim carried on the claims channel as the
  holder's own release carries it, so no claim stands
  held by a finished worker out of this path. (The
  reconciler's stale-claim correction stands as the
  guard for a finish that never lands here at all.)
- ``worker.departed`` / ``worker.died`` close the same
  way, the outcome naming the manner.
- ``worker.flag_stopped`` writes the ``flag_stops``
  row the event states (worker, species, act, tree,
  the stop's moment); ``worker.flag_cleared`` stamps
  its clearance on the standing open stop — the
  clearance's form beside the moment, as the record
  holds it (GR #2245), and the record that the
  owner's word was given beside the form where it
  stands (GR #2277) — and lands the clearance as a
  wake in the same transaction (the managed hold's
  release signal, below).
- ``worker.activity`` writes nothing: an activity line
"""
import time
from .. import domainwake
from .payload import _field, _ts
from .upsert import ensure_worker, repository_for_ref
from .documents import issue_id_for


class WorkerCloseWrites:
    def _close_job(self, worker_id, name, issue_id, outcome, at,
                   proof, *, desk: str = "", door: str = "",
                   current_item=None, stood: bool = False) -> list[str]:
        """The closing worker's open Job, closed in the
        close's own act: the latest open Job — the one
        the event's issue names, where it names a tracked
        one — stamped with the moment and the outcome
        together, as the schema's CHECK requires, the
        proof riding the row. Where no Job stands open,
        the finish writes the record whole instead
        (:meth:`_write_job_whole`, GR #2135): a finish is
        the system's most informative act, and it records
        its engagement even where the opening act could
        not open the Job."""
        query = (
            "SELECT id FROM work_records WHERE worker_id = %s"
            " AND finished_at IS NULL"
        )
        params: list = [worker_id]
        if issue_id is not None:
            query += " AND issue_id = %s"
            params.append(issue_id)
        query += " ORDER BY started_at DESC LIMIT 1"
        job = self.db.execute(query, params).fetchone()
        if job is None:
            return self._write_job_whole(
                worker_id, name, issue_id, outcome, at, proof,
                desk=desk, door=door, current_item=current_item,
                stood=stood)
        self.db.execute(
            "UPDATE work_records SET finished_at = %s, outcome = %s,"
            " proof = %s WHERE id = %s",
            (_ts(at), outcome, proof, int(job[0])),
        )
        self._note("work_records", int(job[0]), name)
        return ["work_record.closed"]

    def _write_job_whole(self, worker_id, name, issue_id, outcome,
                         at, proof, *, desk: str, door: str,
                         current_item, stood: bool) -> list[str]:
        """The finish's own record, written whole where
        no Job stands open (GR #2135), in the finish's
        own transaction: the worker's row stood before
        the finish (``stood`` — read by the caller before
        its ensure, the only moment the fact stands
        exact; a row the finish itself minted is the
        noticing's specimen, not an engagement), and the
        item resolves — from the finish's own refs first
        (the caller resolved them), else from the
        worker's standing ``current_item`` where it
        carries the ref form. Where neither names a
        tracked item, no record stands: the Job's item
        is a foreign key, not a string. The span's
        opening is the worker's twin moment
        (:meth:`_twin_opening`); the moment and the
        outcome stamp together, as the schema's CHECK
        requires, the proof riding the row. The record's
        natural key is the worker, the item, and the
        twin's opening — a redelivered finish writes
        nothing twice, as a redelivered start opens
        nothing twice."""
        if not stood:
            return []
        if issue_id is None:
            issue_id = self._issue_from_ref(current_item)
        if issue_id is None:
            return []
        started = self._twin_opening(worker_id)
        if started is None:
            return []
        standing = self.db.execute(
            "SELECT id FROM work_records WHERE worker_id = %s"
            " AND issue_id = %s AND started_at = %s",
            (worker_id, issue_id, started),
        ).fetchone()
        if standing is not None:
            return []
        job_id = int(self.db.execute(
            "INSERT INTO work_records"
            " (worker_id, issue_id, desk, door, started_at,"
            " finished_at, outcome, proof)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (worker_id, issue_id, desk, door, started,
             _ts(at), outcome, proof),
        ).fetchone()[0])
        self._note("work_records", job_id, name)
        return ["work_record.written"]

    def _twin_opening(self, worker_id):
        """The worker's opening moment, from its twin:
        the earliest ``lower(sys_period)`` across the
        live row and its history — the moment the row
        first stood, which no column on the row itself
        states once its versions have turned over."""
        row = self.db.execute(
            "SELECT MIN(opened) FROM ("
            " SELECT lower(sys_period) AS opened FROM workers"
            " WHERE id = %s"
            " UNION ALL"
            " SELECT lower(sys_period) FROM workers_history"
            " WHERE id = %s"
            ") AS openings",
            (worker_id, worker_id),
        ).fetchone()
        return row[0] if row else None

    def _issue_from_ref(self, ref) -> int | None:
        """The domain issue one standing item reference
        names ("Repo#N"), or None — ``_worker_issue``'s
        parsing, carried for a ``current_item`` string
        the worker's row holds. An untracked issue
        resolves to nothing, on the Job's standing
        discipline."""
        ref = str(ref or "")
        repo = ""
        number = 0
        if "#" in ref:
            head, _, tail = ref.rpartition("#")
            repo = head
            if tail.isdigit():
                number = int(tail)
        elif ref.isdigit():
            number = int(ref)
        if not repo or not number:
            return None
        repo_id = repository_for_ref(self.db, repo)
        if repo_id is None:
            return None
        return issue_id_for(self.db, repo_id, number)

    def worker_exit(self, name: str, *, died: bool,
                    exit_state: str = "", at: float = 0.0) -> list[str]:
        """The launcher's terminal write for a worker the
        house called as a process (GR #1822,
        ``domainlaunch``): the exit the launcher observed,
        written through this side so the notice and the
        twins stand as they do for every write.

        A clean finish writes the close the finish events
        write — the standing finished, the open Job
        closed as finished, the claims cleared in the
        act. Any other exit writes the death as its own
        standing: the row stands ``died`` with the exit
        state on it — never dissolved as a finish, never
        counted among the standing — its open Job closed
        as died with the exit state as its proof, its
        claims cleared in the same act, so the death
        stands in the record for the noticing and the
        revival rule to read in the act. A death stating
        no exit state is refused in plain words: the
        state is the write's whole content."""
        name = str(name or "")
        if not name:
            return []
        if died and not str(exit_state).strip():
            raise ValueError(
                "a death write states its exit state — the "
                "state is the write's whole content, and a "
                "death without it records nothing true")

        def act() -> list[str]:
            # The private sphere's gate (GR #2793): a
            # name a private mark stands on takes no
            # terminal write either — the launcher's
            # exit for a marked seat lands nothing, as
            # every worker landing under the mark lands
            # nothing. The check reads inside the act's
            # own transaction, as the event gate's does.
            from ..privatemarks import is_marked

            if is_marked(self.db, name):
                return []
            # The row as it stands before this act's
            # ensure (GR #2135): whether it stood, and
            # the item it carries — the finish's
            # write-whole reads both, and the ensure
            # below would mint the row and erase the
            # distinction. The launcher states no desk
            # or door; the record it writes carries the
            # schema's empty form for both, stated, not
            # filled.
            standing = self.db.execute(
                "SELECT current_item FROM workers WHERE name = %s"
                " ORDER BY id LIMIT 1",
                (name,),
            ).fetchone()
            stood = standing is not None
            current_item = standing[0] if standing else None
            worker_id = ensure_worker(self.db, name)
            stamp = at or time.time()
            if not died:
                self.db.execute(
                    "UPDATE workers SET standing = 'finished',"
                    " current_item = NULL, door = '',"
                    " assignment_steps = NULL,"
                    " assignment_routing = NULL WHERE id = %s",
                    (worker_id,),
                )
                writes = ["worker.finished"]
                self._note("workers", worker_id, name)
                writes.extend(self._close_job(
                    worker_id, name, None, "finished", stamp, "",
                    current_item=current_item, stood=stood))
            else:
                self.db.execute(
                    "UPDATE workers SET standing = 'died',"
                    " exit_state = %s, current_item = NULL, door = '',"
                    " assignment_steps = NULL,"
                    " assignment_routing = NULL"
                    " WHERE id = %s",
                    (str(exit_state), worker_id),
                )
                writes = ["worker.died_unexpectedly"]
                self._note("workers", worker_id, name)
                writes.extend(self._close_job(
                    worker_id, name, None, "died", stamp,
                    str(exit_state),
                    current_item=current_item, stood=stood))
                # The wake surface's stopped class (GR
                # #1855): the death's wake row lands in
                # the death write's own transaction.
                wake_id = domainwake.record_wake(
                    self.db, domainwake.KIND_WORKER_STOPPED,
                    f"{name} stands died ({exit_state})",
                    worker_id=worker_id,
                    refs={"form": "launcher",
                          "exit_state": str(exit_state)})
                self._note_wake(wake_id, name)
                writes.append("wake.worker-stopped")
            writes.extend(
                self._claims_cleared_at_close(worker_id, name, stamp))
            return writes

        return self._transact(act)

    def _claims_cleared_at_close(self, worker_id, name, at) -> list[str]:
        """The claims a closing worker holds, cleared in
        the finish's own act (GR #1823): the finish is the
        last moment the hold's truth is the worker's own
        to state, so the clear rides the finish's
        transaction rather than waiting for a later pass
        over state the finish may never have written —
        the stale claims of GR #1822's audit stood because
        no finish path touched the claim pair. Each held
        row's pair clears, its declaim carried on the
        claims channel in the channel's standing form,
        exactly as the holder's own release carries it;
        the issues twin records the clear as it records
        every claim movement. A worker holding nothing
        writes nothing extra."""
        held = self.db.execute(
            "SELECT i.id, i.number, r.owner, r.name FROM issues i"
            " JOIN repositories r ON r.id = i.repository_id"
            " WHERE i.claimed_by = %s ORDER BY i.id",
            (worker_id,),
        ).fetchall()
        writes: list[str] = []
        for issue_id, number, owner, repo_name in held:
            repo = f"{owner}/{repo_name}"
            changed = self.db.execute(
                "UPDATE issues SET claimed_by = NULL, claimed_at = NULL"
                " WHERE id = %s AND claimed_by = %s",
                (int(issue_id), worker_id),
            ).rowcount
            if changed:
                self._note("issues", int(issue_id), f"{repo}#{number}")
                self._note_claim(repo, int(number), name, "released", at)
                writes.append("claim.released")
        return writes

    def _worker_flag_stopped(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        refs = _field(event, "refs") or {}
        if not name or not refs.get("species"):
            return []
        worker_id = ensure_worker(self.db, name)
        stopped = _ts(float(_field(event, "occurred_at") or 0.0))
        standing = self.db.execute(
            "SELECT id FROM flag_stops WHERE worker_id = %s"
            " AND species = %s AND stopped_at = %s",
            (worker_id, str(refs["species"]), stopped),
        ).fetchone()
        if standing is not None:
            return []
        stop_id = int(self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act, tree, stopped_at)"
            " VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (worker_id, str(refs["species"]),
             str(refs.get("act_blocked") or ""),
             str(refs.get("tree") or ""), stopped),
        ).fetchone()[0])
        self._note("flag_stops", stop_id, name)
        # The wake surface's stopped class (GR #1855):
        # the stop's wake row lands in the stop's own
        # transaction — a seat stopped on a flag never
        # waits in silence.
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_WORKER_STOPPED,
            f"{name} stands stopped on a flag"
            f" ({refs['species']})",
            worker_id=worker_id,
            refs={"form": "flag-stop",
                  "species": str(refs["species"]),
                  "act": str(refs.get("act_blocked") or ""),
                  "tree": str(refs.get("tree") or ""),
                  "flag_stop_id": stop_id})
        self._note_wake(wake_id, name)
        return ["flag_stop.written", "wake.worker-stopped"]

    def _worker_flag_cleared(self, event) -> list[str]:
        name = str(_field(event, "worker") or "")
        if not name:
            return []
        refs = _field(event, "refs") or {}
        worker_id = ensure_worker(self.db, name)
        standing = self.db.execute(
            "SELECT id FROM flag_stops WHERE worker_id = %s"
            " AND cleared_at IS NULL"
            " ORDER BY stopped_at DESC LIMIT 1",
            (worker_id,),
        ).fetchone()
        if standing is None:
            return []
        stop_id = int(standing[0])
        clearance = str(refs.get("clearance") or "")
        owner_word = str(refs.get("owner_word") or "")
        self.db.execute(
            "UPDATE flag_stops SET cleared_at = %s, clearance = %s,"
            " owner_word = %s"
            " WHERE id = %s",
            (_ts(float(_field(event, "occurred_at") or 0.0)),
             clearance or None, owner_word or None, stop_id),
        )
        # The managed hold's release (GR #2245): the
        # clearance lands as a wake in the clearance's
        # own transaction, as the stop's wake landed in
        # the stop's — the wake surface's stopped class,
        # carrying the clearance's form, routed by the
        # panel's standing derivation to the seat's
        # owning desk, the revival's actor. A clearance
        # that stamps in silence leaves the held seat
        # waiting on a reader; this row is the landing.
        wake_refs = {"form": "flag-clearance",
                     "clearance": clearance,
                     "flag_stop_id": stop_id}
        if owner_word:
            wake_refs["owner_word"] = owner_word
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_WORKER_STOPPED,
            f"{name} stands cleared of its flag stop"
            f" ({clearance})",
            worker_id=worker_id,
            refs=wake_refs)
        self._note_wake(wake_id, name)
        return ["flag_stop.cleared", "wake.flag-clearance"]
