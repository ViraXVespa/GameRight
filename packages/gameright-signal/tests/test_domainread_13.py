from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainread  # noqa: E402


class DomainReadRefreshShapeTests(unittest.TestCase):
    """The read layer's shape since Step 6e
    (GR #2993): no composition and no prepared
    panels stand — every derivation is a view read
    at the asking, and the acts stand the views in
    their dependency tiers."""

    def test_no_composition_and_no_panels_stand(self):
        flat = "\n".join(domainread.READ_STATEMENTS)
        self.assertNotIn("MATERIALIZED VIEW", flat)
        self.assertNotIn("standing_state", flat)
        self.assertNotIn("presentation_refreshes", flat)
        self.assertFalse(hasattr(domainread, "STANDING_STATE_VIEW"))
        self.assertFalse(hasattr(domainread, "read_state"))
        self.assertFalse(hasattr(domainread, "refresh_presentation"))
        names = [name for name, _, _ in domainread.PANELS]
        self.assertNotIn("presentation_state", names)

    def test_the_current_set_stands_on_the_observations_view(self):
        # The workers leg, in Step 6e's form: the
        # current set joins the observations view
        # itself — the derivation the view carries is
        # the one derivation, read at the asking, and
        # no prepared panel stands between them. The
        # doors axis stands on the current set in its
        # turn.
        flat = list(domainread.READ_STATEMENTS)
        view = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_current_workers"))
        self.assertIn("standing_surface_observations", view)
        self.assertNotIn("presentation_", view)
        doors = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_doors"))
        self.assertIn("standing_current_workers", doors)
        self.assertNotIn("presentation_", doors)

    def test_the_observations_view_stands_before_its_consumers(self):
        # The acts' order and the panels' order both
        # carry the dependency: the observations view
        # stands before the current set's view — a
        # view that reads another stands after it —
        # and the panels' register keeps the same
        # order for the reads that resolve by it.
        flat = list(domainread.READ_STATEMENTS)
        observations = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE OR REPLACE VIEW"
                " standing_surface_observations"))
        view = next(
            statement for statement in flat
            if statement.startswith(
                "CREATE OR REPLACE VIEW standing_current_workers"))
        self.assertLess(
            flat.index(observations), flat.index(view))
        names = [name for name, _, _ in domainread.PANELS]
        self.assertLess(
            names.index("presentation_surface_observations"),
            names.index("presentation_workers"))


class DomainReadPostgres_part14:
    def test_a_write_stands_in_every_read_at_the_asking(self):
        # GR #2551's scoped refresh, retired whole by
        # Step 6e (GR #2993): no cycle scopes to its
        # keys because no cycle stands — a corrections
        # write and an issues write both stand in
        # their reads at the asking, the panel's and
        # the page's alike, with no act named between
        # the writes and the reads.
        db = self.db
        db.execute(
            "INSERT INTO reconciler_corrections"
            " (kind, table_name, row_id, ground, corrected_at)"
            " VALUES ('scoped-refresh', 'issues', 7,"
            " 'the live read carries it', now())"
        )
        other = db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2551, 'The unnamed write') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()

        corrections = domainread.read_panel(db, "corrections")
        self.assertIn(
            "scoped-refresh", {c["kind"] for c in corrections})
        drawn = domainread.read_page_state(db)
        self.assertIn(
            "scoped-refresh",
            {c["kind"] for c in drawn["state"]["corrections"]})
        self.assertIn(
            other,
            {i["id"] for i in domainread.read_panel(db, "issues")})
        self.assertIn(
            other, {i["id"] for i in drawn["state"]["issues"]})

    def test_a_write_needs_no_key_to_stand_in_the_read(self):
        # The unnamed key's retirement form: the
        # fail-closed recompose it once drove stands
        # nowhere — a write is read because the read
        # is live, never because a key named its
        # table or a cycle carried it.
        db = self.db
        other = db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2552, 'The marked write') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()
        self.assertIn(
            other,
            {i["id"] for i in domainread.read_panel(db, "issues")})

    def test_no_refresh_record_stands_between_a_write_and_its_read(self):
        # The unreached key's retirement form: pushes
        # once recorded a cycle that moved nothing;
        # since Step 6e no refresh record stands at
        # all — the table itself is retired — and a
        # write the old cycle could not have reached
        # stands in its read at the asking regardless.
        db = self.db
        row = db.execute(
            "SELECT to_regclass('presentation_refreshes')"
        ).fetchone()
        self.assertIsNone(row[0])
        other = db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, 2553, 'The unreached write') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()
        self.assertIn(
            other,
            {i["id"] for i in domainread.read_panel(db, "issues")})

    def test_the_workers_panel_reads_the_observations_live(self):
        # GR #2551, the workers leg, in Step 6e's
        # form: the workers panel reads the
        # observations view live — an observation
        # written to the base table stands in the
        # panel's picture at the asking, and the next
        # observation turns the picture with no cycle
        # named between them.
        db = self.db
        seat = "gr-1767-read-seat"
        self._observe(seat, "started", 30, desk="GameRight",
                      label="GameRight #2551 — the workers leg",
                      issue_ref="GameRight#2551")
        self._observe(seat, "screen", 5,
                      summary="the first act")
        db.commit()

        def pictured_act():
            panel = domainread.read_panel(db, "workers")
            row = next(w for w in panel if w["name"] == seat)
            return row["current_act"]

        self.assertEqual(pictured_act(), "the first act")
        self._observe(seat, "screen", 1,
                      summary="the second act")
        db.commit()
        self.assertEqual(pictured_act(), "the second act")
