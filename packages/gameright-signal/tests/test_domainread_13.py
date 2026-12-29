from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread  # noqa: E402


class DomainReadRefreshShapeTests(unittest.TestCase):
    """The refresh's shape, no server (GR #2551): the
    composition stands on the prepared panels, and
    the acts stand it after them."""

    def test_the_composition_reads_the_panels(self):
        view = domainread.STANDING_STATE_VIEW
        for panel in (
            "presentation_workers", "presentation_issues",
            "presentation_conditions", "presentation_corrections",
            "presentation_wake_entries",
            "presentation_surface_observations",
        ):
            self.assertIn(f"FROM {panel} v", view)
        for source in (
            "standing_current_workers", "standing_issues",
            "standing_conditions", "standing_corrections",
            "standing_wake_entries",
            "standing_surface_observations",
        ):
            self.assertNotIn(f"FROM {source} v", view)

    def test_the_acts_stand_the_panels_before_the_composition(self):
        flat = list(domainread.READ_STATEMENTS)
        composition = flat.index(domainread.STANDING_STATE_VIEW)
        for name, _, _ in domainread.PANELS:
            build = next(
                statement for statement in flat
                if statement.startswith(
                    f"CREATE MATERIALIZED VIEW IF NOT EXISTS {name} ")
            )
            if name == "presentation_state":
                self.assertGreater(flat.index(build), composition)
            else:
                self.assertLess(flat.index(build), composition)

    def test_the_restate_drops_carry_the_cascade(self):
        flat = "\n".join(domainread.READ_STATEMENTS)
        for name in (
            "presentation_workers", "presentation_issues",
            "presentation_wake_entries", "presentation_state",
        ):
            self.assertIn(
                f"DROP MATERIALIZED VIEW IF EXISTS {name} CASCADE",
                flat)

    def test_the_current_set_stands_on_the_prepared_observations_panel(self):
        # GR #2551, the workers leg: the current set
        # joins the prepared observations panel, never
        # the observations view — the Monitor's
        # derivation stands paid once, in its own
        # panel, and the workers panel reads the
        # prepared rows, as the composition reads the
        # panels.
        flat = list(domainread.READ_STATEMENTS)
        view = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_current_workers"))
        self.assertIn("presentation_surface_observations", view)
        self.assertNotIn(
            "standing_surface_observations",
            view.replace(
                "presentation_surface_observations", ""))
        doors = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_doors"))
        # GR #2617: the doors axis stands on the
        # prepared workers panel in its turn — the
        # current set's derivation stands paid
        # once, in the workers panel, and the axis
        # reads the prepared rows.
        self.assertIn("FROM presentation_workers", doors)
        self.assertNotIn("standing_current_workers", doors)

    def test_the_observations_panel_stands_before_its_consumers(self):
        # The acts' order and the panels' order both
        # carry the dependency (GR #2551, the workers
        # leg): the observations panel's build stands
        # before the current set's view — a view that
        # reads a panel stands after it — and before
        # the workers panel's build; the panels
        # refresh in the same order, the composed
        # state last.
        flat = list(domainread.READ_STATEMENTS)
        panel_build = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE MATERIALIZED VIEW IF NOT EXISTS"
                " presentation_surface_observations "))
        view = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_current_workers"))
        workers_build = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE MATERIALIZED VIEW IF NOT EXISTS"
                " presentation_workers "))
        self.assertLess(
            flat.index(panel_build), flat.index(view))
        self.assertLess(
            flat.index(view), flat.index(workers_build))
        names = [name for name, _, _ in domainread.PANELS]
        self.assertLess(
            names.index("presentation_surface_observations"),
            names.index("presentation_workers"))
        self.assertLess(
            names.index("presentation_workers"),
            names.index("presentation_state"))


class DomainReadPostgres_part14:
    def test_a_scoped_refresh_moves_only_the_panels_its_keys_reach(self):
        # GR #2551: the refresh scopes to its keys, and
        # the composed document stands on the prepared
        # panels — a corrections write moves the
        # corrections panel and the document's
        # corrections member, and nothing else; an
        # issues write the cycle does not name stands
        # in neither the issues panel nor the document
        # until a cycle names its table.
        refresher = self._refresher()
        db = self.db
        domainread.refresh_presentation(refresher.db)
        db.execute(
            "INSERT INTO reconciler_corrections"
            " (kind, table_name, row_id, ground, corrected_at)"
            " VALUES ('scoped-refresh', 'issues', 7,"
            " 'the scoped cycle carries it', now())"
        )
        other = db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2551, 'The unnamed write') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()

        record = domainread.refresh_presentation(
            refresher.db, ["reconciler_corrections"])
        self.assertEqual(record["keys"], ["reconciler_corrections"])
        self.assertEqual(record["deferred"], [])
        corrections = domainread.read_panel(db, "corrections")
        self.assertIn(
            "scoped-refresh", {c["kind"] for c in corrections})
        drawn = domainread.read_state(db)
        self.assertIn(
            "scoped-refresh",
            {c["kind"] for c in drawn["state"]["corrections"]})
        self.assertNotIn(
            other,
            {i["id"] for i in domainread.read_panel(db, "issues")})
        self.assertNotIn(
            other, {i["id"] for i in drawn["state"]["issues"]})

        domainread.refresh_presentation(refresher.db, ["issues"])
        self.assertIn(
            other,
            {i["id"] for i in domainread.read_panel(db, "issues")})
        drawn = domainread.read_state(db)
        self.assertIn(
            other, {i["id"] for i in drawn["state"]["issues"]})

    def test_an_unnamed_key_recomposes_whole(self):
        # A key naming no notified table — the marks a
        # stand lays down, 'restand' among them —
        # recomposes the whole set: the fail-closed
        # form, an unread key never guessed at.
        refresher = self._refresher()
        db = self.db
        domainread.refresh_presentation(refresher.db)
        other = db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2552, 'The marked write') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()
        domainread.refresh_presentation(refresher.db, ["restand"])
        self.assertIn(
            other,
            {i["id"] for i in domainread.read_panel(db, "issues")})

    def test_a_key_no_panel_reaches_stands_as_its_record_alone(self):
        # pushes stands in the notification set and no
        # panel's stored query reaches it: a cycle it
        # drives records itself and moves nothing —
        # the prepared state cannot have moved through
        # a table no panel reads.
        refresher = self._refresher()
        db = self.db
        domainread.refresh_presentation(refresher.db)
        other = db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2553, 'The unreached write') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()
        record = domainread.refresh_presentation(
            refresher.db, ["pushes"])
        self.assertEqual(record["keys"], ["pushes"])
        self.assertEqual(record["deferred"], [])
        self.assertNotIn(
            other,
            {i["id"] for i in domainread.read_panel(db, "issues")})

    def test_the_workers_panel_pictures_the_prepared_observations(self):
        # GR #2551, the workers leg: the workers panel
        # stands on the prepared observations panel —
        # an observation written to the base table
        # stands outside the workers panel's picture
        # until the observations panel refreshes, and
        # a cycle naming the observations table
        # refreshes that panel first, so the workers
        # panel in the same cycle pictures the new
        # generation whole.
        refresher = self._refresher()
        db = self.db
        seat = "gr-1767-read-seat"
        self._observe(seat, "started", 30, desk="GameRight",
                      label="GameRight #2551 — the workers leg",
                      issue_ref="GameRight#2551")
        self._observe(seat, "screen", 5,
                      summary="the first act")
        db.commit()
        domainread.refresh_presentation(refresher.db)

        def pictured_act():
            panel = domainread.read_panel(db, "workers")
            row = next(w for w in panel if w["name"] == seat)
            return row["current_act"]

        self.assertEqual(pictured_act(), "the first act")
        self._observe(seat, "screen", 1,
                      summary="the second act")
        db.commit()
        # A cycle the observations table does not
        # drive: the workers panel refreshes and
        # keeps the prepared generation's picture.
        domainread.refresh_presentation(
            refresher.db, ["workers"])
        self.assertEqual(pictured_act(), "the first act")
        # The observations cycle: its panel stands
        # first in the cycle, and the workers panel
        # pictures the new act in the same cycle.
        domainread.refresh_presentation(
            refresher.db, ["surface_observations"])
        self.assertEqual(pictured_act(), "the second act")
