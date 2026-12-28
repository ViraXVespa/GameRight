from __future__ import annotations
from .results import Correction


class ReconcileChecks:
    def _stale_claims(self, result):
        rows = self._rows(
            """
            SELECT i.id, i.number, r.owner, r.name AS repo_name,
                   w.name AS worker_name
            FROM issues i
            JOIN workers w ON w.id = i.claimed_by
            JOIN repositories r ON r.id = i.repository_id
            WHERE w.standing = 'finished' AND i.claimed_by IS NOT NULL
            ORDER BY i.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE issues SET claimed_by = NULL,"
                " claimed_at = NULL WHERE id = %s"
                " AND claimed_by IS NOT NULL",
                (row["id"],),
            ).rowcount
            if changed:
                self._note("issues", row["id"],
                           f"{row['owner']}/{row['repo_name']}"
                           f"#{row['number']}")
                self._record(result, Correction(
                    "stale-claim", "issues", int(row["id"]),
                    f"the holder {row['worker_name']} stands finished; "
                    f"the claim is released"))

    def _orphaned_jobs(self, result):
        rows = self._rows(
            """
            SELECT j.id, w.name AS worker_name,
                   lower(w.sys_period) AS since
            FROM work_records j
            JOIN workers w ON w.id = j.worker_id
            WHERE j.finished_at IS NULL AND w.standing = 'finished'
            ORDER BY j.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE work_records SET finished_at = %s,"
                " outcome = 'reconciled', proof = %s"
                " WHERE id = %s AND finished_at IS NULL",
                (row["since"],
                 f"the worker {row['worker_name']} stands finished; "
                 f"the pass closes the Job its finish left open",
                 row["id"]),
            ).rowcount
            if changed:
                self._note("work_records", row["id"], row["worker_name"])
                self._record(result, Correction(
                    "orphaned-job", "work_records", int(row["id"]),
                    f"the worker {row['worker_name']} stands finished; "
                    f"its open Job is closed as reconciled"))

    def _stranded_worktrees(self, result):
        rows = self._rows(
            """
            SELECT q.id, q.name FROM worktree_queue q
            JOIN work_records j ON j.id = q.job_id
            WHERE q.state = 'taken' AND j.finished_at IS NOT NULL
            ORDER BY q.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE worktree_queue SET state = 'spent'"
                " WHERE id = %s AND state = 'taken'",
                (row["id"],),
            ).rowcount
            if changed:
                self._note("worktree_queue", row["id"], row["name"])
                self._record(result, Correction(
                    "stranded-worktree", "worktree_queue",
                    int(row["id"]),
                    "the Job that took the entry stands finished; "
                    "the entry is retired to spent"))

    def _stranded_resources(self, result):
        rows = self._rows(
            """
            SELECT q.id, q.queue, w.name AS worker_name,
                   lower(w.sys_period) AS since
            FROM resource_queue q
            JOIN workers w ON w.id = q.worker_id
            WHERE q.state = 'started' AND w.standing = 'finished'
            ORDER BY q.id
            """)
        for row in rows:
            changed = self.db.execute(
                "UPDATE resource_queue SET state = 'failed',"
                " error = %s, finished_at = %s"
                " WHERE id = %s AND state = 'started'",
                ("the holding worker stands finished — reconciled",
                 row["since"], row["id"]),
            ).rowcount
            if changed:
                self._note("resource_queue", row["id"], row["queue"])
                self._record(result, Correction(
                    "stranded-resource", "resource_queue",
                    int(row["id"]),
                    f"the holding worker {row['worker_name']} stands "
                    f"finished; the started entry is failed as "
                    f"reconciled"))

    def _close_unclosed_ends(self, result):
        """The fifth correction (GR #1951): a seat
        whose end stands observed in the surface
        member while its row stands open is closed by
        this pass — the worker's standing, its open
        Job closed as finished at the observed end,
        and its claims released, all in the pass's own
        transaction, the observed end as the ground.
        No desk hand and no seat act stands in the
        path; an end the member has not observed is
        not this correction's to invent.

        The condition carries a second evidence leg
        (GR #2298): the board's own close. The
        Monitor's stamp can never observe a foreground
        seat (GR #2285's ground), so the observed leg
        alone left every such seat's end outside the
        derivation's reach; the journal generation's
        derivation (GR #1419) keyed on the item the
        board showed closed, and this leg restores
        that evidence in the domain form — the seat's
        current engagement's item stands closed, the
        close and the seat's engagement both a full
        hour standing (a seat working its landing
        tail is never closed mid-tail), no flag stop
        holding the seat, and no other engagement
        standing against it — the later-engagement
        scan ranges over the seat's other engagements
        only (GR #2469): the judged engagement itself,
        even one begun after its item closed, is the
        evidence, not a bar to it. The hour
        reads the engagement's own start, not the
        worker row's current version (GR #2469): a
        row rewrite — a redelivered start's re-open,
        a parent join, a liveness stamp — states
        nothing about how long the seat has stood,
        and the version's birth restarted the hour
        for every seat the GR #2464 drain redelivered,
        leaving finished courses standing open behind
        a guard that measured their paperwork. The correction
        is one form over both legs: the Job closes at
        the condition's ``since`` — the observed end
        on the first leg, the board's close on the
        second — and the ground on the correction's
        record states which evidence stood."""
        rows = self._rows(
            "SELECT row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'unclosed-end'"
            " ORDER BY row_id")
        for row in rows:
            worker_id = int(row["row_id"])
            changed = self.db.execute(
                "UPDATE workers SET standing = 'finished',"
                " current_item = NULL"
                " WHERE id = %s AND standing = 'open'",
                (worker_id,),
            ).rowcount
            if not changed:
                continue
            self._note("workers", worker_id, row["key"])
            job = self._row(
                "SELECT id FROM work_records"
                " WHERE worker_id = %s AND finished_at IS NULL"
                " ORDER BY started_at DESC LIMIT 1",
                (worker_id,))
            if job is not None:
                self.db.execute(
                    "UPDATE work_records SET finished_at = %s,"
                    " outcome = 'finished', proof = %s"
                    " WHERE id = %s",
                    (row["since"],
                     "closed by the reconciler from the"
                     " unclosed-end condition (GR #1951,"
                     " GR #2298)",
                     int(job["id"])),
                )
                self._note("work_records", int(job["id"]),
                           row["key"])
            held = self._rows(
                "SELECT i.id, i.number, r.owner, r.name"
                " AS repo_name FROM issues i"
                " JOIN repositories r"
                " ON r.id = i.repository_id"
                " WHERE i.claimed_by = %s ORDER BY i.id",
                (worker_id,))
            for issue in held:
                cleared = self.db.execute(
                    "UPDATE issues SET claimed_by = NULL,"
                    " claimed_at = NULL WHERE id = %s"
                    " AND claimed_by = %s",
                    (int(issue["id"]), worker_id),
                ).rowcount
                if cleared:
                    self._note(
                        "issues", int(issue["id"]),
                        f"{issue['owner']}/{issue['repo_name']}"
                        f"#{issue['number']}")
            self._record(result, Correction(
                "unclosed-end", "workers", worker_id,
                row["ground"]))
