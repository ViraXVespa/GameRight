from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403


class DomainReadPostgres_part19:
    """The desk resolution (GR #2825): a standing
    worker's desk derives from the records that carry
    ownership — the parent chain first, then the
    root's Jobs' desk, the Monitor's stated desk, the
    house seat form, and the name's own opening desk
    statement — and a worker no record assigns stands
    nowhere in the current set: it stands in the
    conditions picture as worker-desk-unresolved, the
    named derivation defect, and there is no root
    population in the document."""

    def _desk_of(self, worker_id):
        return self.db.execute(
            "SELECT desk_id, desk_name FROM standing_workers"
            " WHERE id = %s", (worker_id,)).fetchone()

    def _current_names(self):
        return {r[0] for r in self.db.execute(
            "SELECT name FROM standing_current_workers"
        ).fetchall()}

    def _observation(self, worker, desk, at, kind="started"):
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, summary, label, desk, issue_ref,"
            " occurred_at, source_key)"
            " VALUES (%s, %s, '', '', %s, '',"
            " to_timestamp(%s), %s)",
            (worker, kind, desk, at,
             f"specimen:{worker}:{kind}:{at}"))

    def test_the_resolution_order_and_the_no_root_rule(self):
        import time

        now = time.time()
        db = self.db
        # A second desk, its repository, its issue, and
        # its assignment — the seat form's ground.
        dd = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('DepthDriver', 'desk') RETURNING id"
        ).fetchone()[0]
        dd_repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver') RETURNING id"
        ).fetchone()[0]
        dd_issue = db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2825, 'The desk resolution')"
            " RETURNING id", (dd_repo,)).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap)"
            " VALUES (%s, 'DepthDriver', %s, 'signal.page', 2)",
            (dd, dd_repo))
        # The desk stands registered in the record's
        # own form (GR #3074): the stated-desk legs of
        # the resolution read the derived enrolled
        # set, and a bare workers row enrols nothing.
        db.execute(
            "INSERT INTO desk_parents"
            " (desk_name, parent_surface, standing, source,"
            " source_key)"
            " VALUES ('DepthDriver', 'muse', 'stated',"
            " 'declaration', 'declaration:link:DepthDriver')"
            " ON CONFLICT (source_key) DO NOTHING")

        # (a) An agent-id worker whose Monitor statement
        # names its desk stands under that desk.
        agent = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('aaaaaaaa-2825-0000-0000-000000000001', '')"
            " RETURNING id").fetchone()[0]
        self._observation(
            "aaaaaaaa-2825-0000-0000-000000000001",
            "DepthDriver", now)

        # (b) A reported row whose Job states its desk
        # in a retired alias stands under the standing
        # name.
        job_seat = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('jobdesk-seat', 'seat') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, started_at) VALUES (%s, %s,"
            " 'DepthDriver HQ', to_timestamp(%s))",
            (job_seat, self.issue, now))

        # (c) A row in the house seat form resolves
        # through its card's repository assignment.
        form_seat = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('dd-2825-specimen', 'seat') RETURNING id"
        ).fetchone()[0]

        # (d) A free-text row naming its desk in its own
        # opening words stands under it.
        text_seat = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('DepthDriver desk (specimen refill"
            " act)', 'seat') RETURNING id").fetchone()[0]

        # (d2) A root the write path minted as a stated
        # parent — no desk kind, no assignment — stands
        # as a desk row in the parent form, and its
        # child inherits it. Its registration stands in
        # the record beside it (GR #3074): the parent
        # form reads the derived enrolled set, as every
        # parenting derivation now does.
        wrapper = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('WrapperDesk', '') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO desk_parents"
            " (desk_name, parent_surface, standing, source,"
            " source_key)"
            " VALUES ('WrapperDesk', 'muse', 'stated',"
            " 'declaration', 'declaration:link:WrapperDesk')"
            " ON CONFLICT (source_key) DO NOTHING")
        wrapped = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('wrapped-seat', 'seat', %s)"
            " RETURNING id", (wrapper,)).fetchone()[0]

        # (e) A worker no record assigns.
        orphan = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('orphan-seat', 'seat') RETURNING id"
        ).fetchone()[0]

        # (f) An observed-only name the Monitor states
        # under its own id — no desk record assigns it.
        self._observation(
            "bbbbbbbb-2825-0000-0000-000000000002",
            "bbbbbbbb-2825-0000-0000-000000000002", now)
        # (g) An observed-only name under a stated desk.
        self._observation(
            "cccccccc-2825-0000-0000-000000000003",
            "GameRight", now)
        db.commit()

        # The resolution, leg by leg.
        self.assertEqual(self._desk_of(agent),
                         (dd, "DepthDriver"))
        self.assertEqual(self._desk_of(job_seat),
                         (dd, "DepthDriver"))
        self.assertEqual(self._desk_of(form_seat),
                         (dd, "DepthDriver"))
        self.assertEqual(self._desk_of(text_seat),
                         (dd, "DepthDriver"))
        self.assertEqual(self._desk_of(wrapper),
                         (wrapper, "WrapperDesk"))
        self.assertEqual(self._desk_of(wrapped),
                         (wrapper, "WrapperDesk"))
        self.assertEqual(self._desk_of(orphan), (None, None))

        # The standing gr- form's parenting is unchanged:
        # the fixture seat stands under GameRight by its
        # chain, in the set.
        self.assertEqual(self._desk_of(self.seat),
                         (self.desk, "GameRight"))

        # The current set's observed branch reads the
        # observations view live: the set below is
        # read at the asking, no act between the
        # writes and the read.

        # The current set carries the resolved rows and
        # the observed name under its desk — and no root
        # population: the unassigned stand nowhere in it.
        current = self._current_names()
        for name in ("aaaaaaaa-2825-0000-0000-000000000001",
                     "jobdesk-seat", "dd-2825-specimen",
                     "DepthDriver desk (specimen refill act)",
                     "WrapperDesk", "wrapped-seat",
                     "cccccccc-2825-0000-0000-000000000003",
                     "gr-1767-read-seat"):
            self.assertIn(name, current)
        self.assertNotIn("orphan-seat", current)
        self.assertNotIn(
            "bbbbbbbb-2825-0000-0000-000000000002", current)

        # The unassigned stand in the conditions picture
        # as the named defect, each on its own table.
        pictured = {(r[0], r[1]) for r in db.execute(
            "SELECT \"table\", key FROM standing_conditions"
            " WHERE condition = 'worker-desk-unresolved'"
        ).fetchall()}
        self.assertEqual(pictured, {
            ("workers", "orphan-seat"),
            ("surface_observations",
             "bbbbbbbb-2825-0000-0000-000000000002"),
        })

        # The scene — the scene binding over the
        # current set, read live — carries the
        # resolved agent-id worker and not the
        # orphan.
        scene = {r[0] for r in db.execute(
            "SELECT name FROM standing_scene_workers"
        ).fetchall()}
        self.assertIn(
            "aaaaaaaa-2825-0000-0000-000000000001", scene)
        self.assertNotIn("orphan-seat", scene)
