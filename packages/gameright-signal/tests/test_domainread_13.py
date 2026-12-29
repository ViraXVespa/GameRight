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
