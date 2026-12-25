from __future__ import annotations

"""- ``worker.finished`` closes the worker's standing and
  its open Job (the moment and the outcome stamped
  together, as the schema's CHECK requires; the proof
  the event carries rides the row) and clears every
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
  its clearance on the standing open stop.
- ``worker.activity`` writes nothing: an activity line
"""
import time
from .. import claiming, domainwake
from .payload import _field, _ts
from .upsert import ensure_worker


class WorkerCloseWrites:
    def _close_job(self, worker_id, name, issue_id, outcome, at,
                   proof) -> list[str]:
        """The closing worker's open Job, closed in the
        close's own act: the latest open Job — the one
        the event's issue names, where it names a tracked
        one — stamped with the moment and the outcome
        together, as the schema's CHECK requires, the
        proof riding the row."""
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
            return []
        self.db.execute(
            "UPDATE work_records SET finished_at = %s, outcome = %s,"
            " proof = %s WHERE id = %s",
            (_ts(at), outcome, proof, int(job[0])),
        )
        self._note("work_records", int(job[0]), name)
        return ["work_record.closed"]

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
            worker_id = ensure_worker(self.db, name)
            stamp = at or time.time()
            if not died:
                self.db.execute(
                    "UPDATE workers SET standing = 'finished',"
                    " current_item = NULL WHERE id = %s",
                    (worker_id,),
                )
                writes = ["worker.finished"]
                self._note("workers", worker_id, name)
                writes.extend(self._close_job(
                    worker_id, name, None, "finished", stamp, ""))
            else:
                self.db.execute(
                    "UPDATE workers SET standing = 'died',"
                    " exit_state = %s, current_item = NULL"
                    " WHERE id = %s",
                    (str(exit_state), worker_id),
                )
                writes = ["worker.died_unexpectedly"]
                self._note("workers", worker_id, name)
                writes.extend(self._close_job(
                    worker_id, name, None, "died", stamp,
                    str(exit_state)))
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
        worker_id = ensure_worker(self.db, name)
        changed = self.db.execute(
            "UPDATE flag_stops SET cleared_at = %s"
            " WHERE id = (SELECT id FROM flag_stops WHERE worker_id = %s"
            " AND cleared_at IS NULL ORDER BY stopped_at DESC LIMIT 1)",
            (_ts(float(_field(event, "occurred_at") or 0.0)), worker_id),
        ).rowcount
        if changed:
            return ["flag_stop.cleared"]
        return []
