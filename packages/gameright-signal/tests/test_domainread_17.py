from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread  # noqa: E402
from gameright.signal.domainread import conditions_sql  # noqa: E402


class DomainReadConditionsPreparedShapeTests(unittest.TestCase):
    """The conditions' reads, no server (GR #2617's
    arms, in Step 6e's form): the movements and
    workers arms stand on the standing views — the
    prepared panels they read retired whole
    (GR #2993) — and the acts and the panels' order
    carry the tiers."""

    def test_the_movements_arms_read_the_movements_view(self):
        by_kind = {b.kind: b.sql for b in conditions_sql.CONDITION_BRANCHES}
        for kind in (
            "stale-claim", "orphaned-job", "stranded-worktree",
            "stranded-resource", "died-unexpectedly",
        ):
            self.assertIn(
                "standing_worker_movements mv", by_kind[kind])
            self.assertNotIn(
                "presentation_worker_movements", by_kind[kind])
        whole = "\n".join(
            b.sql for b in conditions_sql.CONDITION_BRANCHES)
        self.assertNotIn("presentation_", whole)

    def test_the_workers_arms_read_the_current_set(self):
        by_kind = {b.kind: b.sql for b in conditions_sql.CONDITION_BRANCHES}
        self.assertIn(
            "standing_worker_movements mv",
            by_kind["quiet-seat-residue"])
        self.assertIn(
            "standing_current_workers sw", by_kind["quiet-seat-residue"])
        self.assertEqual(
            by_kind["open-course-silence"].count(
                "standing_current_workers sw"),
            2)
        whole = "\n".join(
            b.sql for b in conditions_sql.CONDITION_BRANCHES)
        self.assertNotIn("presentation_", whole)

    def test_the_panels_stand_in_the_standing_order(self):
        names = [name for name, _, _ in domainread.PANELS]
        self.assertLess(
            names.index("presentation_worker_movements"),
            names.index("presentation_conditions"))
        self.assertLess(
            names.index("presentation_workers"),
            names.index("presentation_doors"))
        self.assertLess(
            names.index("presentation_workers"),
            names.index("presentation_conditions"))

    def test_the_acts_stand_the_tiers_in_order(self):
        flat = list(domainread.READ_STATEMENTS)

        def view(name):
            return next(
                statement for statement in flat
                if statement.startswith(
                    f"CREATE OR REPLACE VIEW {name}"))

        # The conditions view stands on the movements
        # and current-set views: its act stands after
        # theirs. The doors axis in the same tier.
        self.assertLess(
            flat.index(view("standing_worker_movements")),
            flat.index(view("standing_conditions")))
        self.assertLess(
            flat.index(view("standing_current_workers")),
            flat.index(view("standing_conditions")))
        self.assertLess(
            flat.index(view("standing_current_workers")),
            flat.index(view("standing_doors")))


class DomainReadPostgres_part17:
    def test_the_conditions_panel_reads_the_movements_live(self):
        # GR #2617's arms in Step 6e's form: the
        # conditions panel reads the movements view
        # live — a movement written to the base
        # tables stands in the panel's picture at
        # the asking, and the picture turns with the
        # movement itself, no cycle between them.
        db = self.db
        seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id,"
            " sys_period) VALUES ('gr-2617-movements-seat',"
            " 'seat', %s, tstzrange(clock_timestamp()"
            " - interval '3 hours', NULL)) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        claimed = db.execute(
            "INSERT INTO issues (repository_id, number,"
            " title, claimed_by, claimed_at, updated_at)"
            " VALUES (%s, 2617, 'The held claim', %s,"
            " clock_timestamp() - interval '3 hours',"
            " clock_timestamp() - interval '3 hours')"
            " RETURNING id",
            (self.repo, seat),
        ).fetchone()[0]
        db.commit()

        def pictured():
            panel = domainread.read_panel(db, "conditions")
            return {
                row["key"] for row in panel
                if row["condition"] == "stale-claim"}

        self.assertIn(
            "ViraXVespa/GameRight#2617", pictured())
        # The seat moves: a fresh Job on the claimed
        # issue, its finish the seat's last movement
        # in the base tables.
        db.execute(
            "INSERT INTO work_records (worker_id,"
            " issue_id, desk, door, started_at,"
            " finished_at, outcome, proof)"
            " VALUES (%s, %s, 'GameRight', 'signal',"
            " clock_timestamp(), clock_timestamp(),"
            " 'finished', 'GR #2617 specimen')",
            (seat, claimed),
        )
        db.commit()
        # The retired form's intermediate step stood
        # here: a cycle the movement's table did not
        # drive, refreshing the conditions panel
        # while the picture kept the prepared
        # generation. No cycle stands since Step 6e
        # — the step is retired with its subject —
        # and the read at the asking already turns
        # with the movement.
        self.assertNotIn(
            "ViraXVespa/GameRight#2617", pictured())
