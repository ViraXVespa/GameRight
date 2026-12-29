from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread  # noqa: E402
from gameright.signal.domainread import conditions_sql  # noqa: E402


class DomainReadConditionsPreparedShapeTests(unittest.TestCase):
    """The conditions panel's prepared reads, no
    server (GR #2617): the movements and workers
    arms stand on the prepared panels, and the
    acts and the panels' order carry the tiers."""

    def test_the_movements_arms_read_the_prepared_movements_panel(self):
        by_kind = {b.kind: b.sql for b in conditions_sql.CONDITION_BRANCHES}
        for kind in (
            "stale-claim", "orphaned-job", "stranded-worktree",
            "stranded-resource", "died-unexpectedly",
        ):
            self.assertIn(
                "presentation_worker_movements mv", by_kind[kind])
            self.assertNotIn(
                "standing_worker_movements", by_kind[kind])
        whole = "\n".join(
            b.sql for b in conditions_sql.CONDITION_BRANCHES)
        self.assertNotIn("standing_worker_movements", whole)

    def test_the_workers_arms_read_the_prepared_workers_panel(self):
        by_kind = {b.kind: b.sql for b in conditions_sql.CONDITION_BRANCHES}
        self.assertIn(
            "presentation_worker_movements mv",
            by_kind["quiet-seat-residue"])
        self.assertIn(
            "presentation_workers sw", by_kind["quiet-seat-residue"])
        self.assertEqual(
            by_kind["open-course-silence"].count(
                "presentation_workers sw"),
            2)
        whole = "\n".join(
            b.sql for b in conditions_sql.CONDITION_BRANCHES)
        self.assertNotIn("standing_workers sw", whole)

    def test_the_panels_stand_in_the_refresh_order(self):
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

        def build(name):
            return next(
                statement for statement in flat
                if statement.startswith(
                    "CREATE MATERIALIZED VIEW IF NOT EXISTS "
                    f"{name} "))

        def view(name):
            return next(
                statement for statement in flat
                if statement.startswith(
                    f"CREATE OR REPLACE VIEW {name}"))

        # The conditions view stands on the movements
        # and workers panels: its act stands after
        # their builds, and its panel's build behind
        # it. The doors axis in the same tier.
        self.assertLess(
            flat.index(build("presentation_worker_movements")),
            flat.index(view("standing_conditions")))
        self.assertLess(
            flat.index(build("presentation_workers")),
            flat.index(view("standing_conditions")))
        self.assertLess(
            flat.index(view("standing_conditions")),
            flat.index(build("presentation_conditions")))
        self.assertLess(
            flat.index(build("presentation_workers")),
            flat.index(view("standing_doors")))
        self.assertLess(
            flat.index(view("standing_doors")),
            flat.index(build("presentation_doors")))


class DomainReadPostgres_part17:
    def test_the_conditions_panel_pictures_the_prepared_movements(self):
        # GR #2617: the conditions panel stands on
        # the prepared movements panel — a movement
        # written to the base tables stands outside
        # the panel's picture until the movements
        # panel refreshes, and a cycle naming the
        # movement's table refreshes that panel
        # before the conditions panel, so the
        # picture turns in the same cycle.
        refresher = self._refresher()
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
        domainread.refresh_presentation(refresher.db)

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
        # A cycle the movement's table does not
        # drive: the conditions panel refreshes and
        # keeps the prepared generation's picture.
        domainread.refresh_presentation(
            refresher.db, ["wake_entries"])
        self.assertIn(
            "ViraXVespa/GameRight#2617", pictured())
        # The movement's own cycle: the movements
        # panel stands before the conditions panel
        # in it, and the picture turns.
        domainread.refresh_presentation(
            refresher.db, ["work_records"])
        self.assertNotIn(
            "ViraXVespa/GameRight#2617", pictured())
