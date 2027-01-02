from __future__ import annotations
from datetime import datetime, timezone
from .payload import _field, _ts
from .upsert import ensure_repository


class WorktreeWrites:
    def worktree_movement(self, change) -> list[str]:
        """One worktree pool movement (GR #1731's
        PoolChange, or a dict of its shape), written as
        its ``worktree_queue`` row. Returns the writes
        performed."""
        action = _field(change, "action")
        handler = {
            "prepared": self._worktree_prepared,
            "assigned": self._worktree_assigned,
            "released": self._worktree_retired,
            "quarantined": self._worktree_retired,
        }.get(str(action))
        if handler is None:
            return []
        return self._transact(lambda: handler(change))

    def trigger_firing(self, name: str, outcome: str, detail: str = "",
                       at: float | None = None) -> list[str]:
        """One named producer's firing, recorded in the
        receipts rule's form (GR #1565's rule, carried onto
        this layer): only a failed firing leaves a row — a
        firing that completed its act stamps its trigger's
        ``last_success_at`` and nothing else stands. This
        is the trigfire adoption's writer (GR #1728's
        deployment remainder, completed at GR #1769's
        cutover): the deployment-local producers keep
        firing through trigfire.py's drain, and a serve
        standing on this layer lands their outcomes here.
        A ``refused`` or ``failed`` outcome is a failed
        firing; ``delivered``, ``quiet`` and ``latched``
        completed theirs. An outcome outside that set is
        itself recorded as a failure, never read as a
        success."""
        name = str(name or "").strip()
        if not name:
            return []

        def act() -> list[str]:
            stamp = _ts(float(at)) if at else datetime.now(timezone.utc)
            row = self.db.execute(
                "SELECT id FROM triggers WHERE name = %s", (name,),
            ).fetchone()
            if row is None:
                trigger_id = int(self.db.execute(
                    "INSERT INTO triggers (name) VALUES (%s) RETURNING id",
                    (name,),
                ).fetchone()[0])
            else:
                trigger_id = int(row[0])
            if str(outcome) in ("delivered", "quiet", "latched"):
                self.db.execute(
                    "UPDATE triggers SET last_success_at = %s WHERE id = %s",
                    (stamp, trigger_id),
                )
                self._note("triggers", trigger_id, name)
                return ["trigger.stamped"]
            if str(outcome) in ("refused", "failed"):
                error = str(detail or outcome)
            else:
                error = (f"the firing's outcome {outcome!r} is not one "
                         "the receipts rule knows — recorded as a failure")
            fire_id = int(self.db.execute(
                "INSERT INTO trigger_fires (trigger_id, fired_at, error)"
                " VALUES (%s, %s, %s) RETURNING id",
                (trigger_id, stamp, error),
            ).fetchone()[0])
            self._note("trigger_fires", fire_id, name)
            return ["trigger.fire_recorded"]

        return self._transact(act)

    def _worktree_row(self, path: str, states: tuple[str, ...]) -> int | None:
        marks = ", ".join(["%s"] * len(states))
        row = self.db.execute(
            f"SELECT id FROM worktree_queue WHERE path = %s"
            f" AND state IN ({marks}) ORDER BY prepped_at DESC LIMIT 1",
            (path, *states),
        ).fetchone()
        return int(row[0]) if row is not None else None

    def _worktree_prepared(self, change) -> list[str]:
        path = str(_field(change, "path") or "")
        repo = str(_field(change, "repo") or "")
        if not path or not repo:
            return []
        if self._worktree_row(path, ("prepped",)) is not None:
            return []
        repo_id = ensure_repository(self.db, repo)
        base = str(_field(change, "base") or "")
        at = _field(change, "at")
        # A row's name is its tree's own name — and a
        # slot's tree (GR #2361) carries its slot's name:
        # the tree stands inside the slot dir as its
        # "tree", and the slot is the standing dir the
        # queue's rows name.
        parts = [p for p in path.replace("\\", "/").split("/")
                 if p]
        name = parts[-1] if parts else ""
        if name == "tree" and len(parts) > 1 \
                and parts[-2].startswith("slot-"):
            name = parts[-2]
        row_id = int(self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id, preparation, state, prepped_at)"
            " VALUES (%s, %s, %s, %s, 'prepped', %s) RETURNING id",
            (name, path, repo_id,
             f"clean tree at {base}" if base else "clean tree at the base",
             _ts(float(at)) if at else datetime.now(timezone.utc)),
        ).fetchone()[0])
        self._note("worktree_queue", row_id, path)
        return ["worktree.prepared"]

    def _worktree_assigned(self, change) -> list[str]:
        path = str(_field(change, "path") or "")
        if not path:
            return []
        row_id = self._worktree_row(path, ("prepped",))
        if row_id is None:
            return ["worktree.no_prepped_row"]
        at = _field(change, "at")
        # The take starts the job's first phase (GR
        # #2361, the phase choreography): the tree
        # stands prepared by the act that hands it
        # over, so the row stands ready at phase 0,
        # no worker in it yet. The take also writes
        # the job's declared role where the dispatch
        # stated one (slice 3, the protocol cutting):
        # the role the first phase runs under, the
        # name the queue cuts the tree's set to. The
        # take likewise writes the merge-beneath flag
        # where the dispatch declared it (slice 5):
        # the queue pulls main beneath the job while
        # the flag stands. And it writes the job's
        # declared routing where the dispatch stated
        # one (slice 6, the routing variable): the
        # grouping the queue derives each phase's
        # worker by.
        self.db.execute(
            "UPDATE worktree_queue SET state = 'taken', taken_at = %s,"
            " ready = 1, in_use = 0, job_phase = 0"
            " WHERE id = %s",
            (_ts(float(at)) if at else datetime.now(timezone.utc), row_id),
        )
        role = str(_field(change, "role") or "")
        if role:
            self.db.execute(
                "UPDATE worktree_queue SET role = %s"
                " WHERE id = %s",
                (role, row_id),
            )
        routing = str(_field(change, "routing") or "")
        if routing:
            self.db.execute(
                "UPDATE worktree_queue SET routing = %s"
                " WHERE id = %s",
                (routing, row_id),
            )
        if _field(change, "merge_beneath"):
            self.db.execute(
                "UPDATE worktree_queue SET merge_beneath = 1"
                " WHERE id = %s",
                (row_id,),
            )
        worker = str(_field(change, "worker") or "")
        if worker:
            # The take records its holder's name on the
            # row (GR #2790), whether or not the Job
            # link stands below: the link is the reap's
            # first read, the name its standing second.
            self.db.execute(
                "UPDATE worktree_queue SET worker = %s WHERE id = %s",
                (worker, row_id),
            )
            # The link itself is the Job's own act's
            # statement (GR #3191, on GR #3182's
            # verdict): the take links the open Job
            # whose own record names this row as its
            # tree — never a Job found by an ambient
            # standing match on the worker's name,
            # which bound a previous run's open record
            # over the run's own fresh one (row 315,
            # run 051319).
            job = self.db.execute(
                "SELECT id FROM work_records"
                " WHERE worktree_queue_id = %s"
                " AND finished_at IS NULL"
                " ORDER BY started_at DESC LIMIT 1",
                (row_id,),
            ).fetchone()
            if job is not None:
                self.db.execute(
                    "UPDATE worktree_queue SET job_id = %s WHERE id = %s",
                    (int(job[0]), row_id),
                )
        self._note("worktree_queue", row_id, path)
        return ["worktree.taken"]

    def worktree_bound(self, row_id: int, *, name: str,
                       path: str, worker: str = "",
                       role: str = "",
                       merge_beneath: bool = False,
                       routing: str = "",
                       at: float | None = None) -> list[str]:
        """The dispatch take's binding (GR #2246): the
        prepped row the take drew, re-keyed to its
        course in one transaction — the row stands
        ``taken`` under the course's name at the course
        tree's path, ``taken_at`` stamped, and the
        open Job whose own record names the row linked
        where one stands (GR #3191, on GR #3182's
        verdict: the link is the Job's own act's
        statement — the assignment draw places it —
        never an ambient standing match on the
        worker's name; at a first dispatch no Job
        names the row yet — the emission's own
        ingestion opens it — and the row records the
        take without the link, the ``assigned`` act's
        own boundary); the holder's
        name stands recorded on the row either way
        (GR #2790), the reap's second read where the
        link never stood. The binding
        also stands the job's first phase (GR #2361,
        the phase choreography): the take verified the
        tree prepared before it bound, so the row
        stands ``ready`` at phase 0, no worker in it
        yet — the flags' start every take writes. And
        it writes the job's declared role (slice 3,
        the protocol cutting) where the dispatch stated
        one: the role the first phase runs under. And
        it writes the merge-beneath flag (slice 5)
        where the dispatch declared it: the queue pulls
        main beneath the job while the flag stands. And
        it writes the job's declared routing (slice 6,
        the routing variable) where the dispatch
        declared one: the grouping the queue derives
        each phase's worker by. A
        row that no longer stands prepped binds
        nothing: the take raced another take, and the
        empty return names it for the caller's refusal."""

        def act() -> list[str]:
            stamp = _ts(float(at)) if at \
                else datetime.now(timezone.utc)
            row = self.db.execute(
                "UPDATE worktree_queue SET name = %s,"
                " path = %s, state = 'taken', taken_at = %s,"
                " ready = 1, in_use = 0, job_phase = 0,"
                " role = %s, merge_beneath = %s, routing = %s,"
                " worker = %s"
                " WHERE id = %s AND state = 'prepped'"
                " RETURNING id",
                (name, path, stamp, str(role),
                 1 if merge_beneath else 0, str(routing),
                 str(worker), int(row_id)),
            ).fetchone()
            if row is None:
                return []
            if worker:
                # The Job's own act's statement, as in
                # the assigned act (GR #3191): the open
                # Job whose own record names this row.
                job = self.db.execute(
                    "SELECT id FROM work_records"
                    " WHERE worktree_queue_id = %s"
                    " AND finished_at IS NULL"
                    " ORDER BY started_at DESC LIMIT 1",
                    (int(row_id),),
                ).fetchone()
                if job is not None:
                    self.db.execute(
                        "UPDATE worktree_queue SET job_id = %s"
                        " WHERE id = %s",
                        (int(job[0]), int(row_id)),
                    )
            self._note("worktree_queue", int(row_id), path)
            return ["worktree.bound"]

        return self._transact(act)

    def _worktree_retired(self, change) -> list[str]:
        path = str(_field(change, "path") or "")
        if not path:
            return []
        row_id = self._worktree_row(path, ("prepped", "taken"))
        if row_id is None:
            return []
        at = _field(change, "at")
        stamp = _ts(float(at)) if at \
            else datetime.now(timezone.utc)
        # The schema's law: a row that leaves 'prepped'
        # carries its taken_at — a quarantine takes a
        # prepped row out of the pool unhanded, and the
        # stamp records the moment it left (a taken
        # row's own stamp already stands and is kept).
        self.db.execute(
            "UPDATE worktree_queue SET state = 'spent',"
            " taken_at = COALESCE(taken_at, %s)"
            " WHERE id = %s",
            (stamp, row_id),
        )
        self._note("worktree_queue", row_id, path)
        return ["worktree.spent"]
