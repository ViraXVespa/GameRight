from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part9:
    """The read layer's diff apply (GR #2210): the
    record that stands the layer down, the struck
    record that re-applies as a diff, and the changed
    view that is the one act replaced."""

    def test_the_layer_stands_down_when_its_record_agrees(self):
        # setUp's apply wrote the record in this
        # build's form: a re-apply reads it and stands
        # down, no statement of the set executed.
        report = domainread.apply_read_layer(self.db)
        self.assertTrue(report["standing"])
        self.assertEqual(report["executed"], 0)
        self.assertEqual(
            report["skipped"], len(domainread.READ_STATEMENTS))
        row = self.db.execute(
            "SELECT statements_hash, statements"
            " FROM read_layer_standings WHERE id = 1"
        ).fetchone()
        self.assertEqual(
            row[0], domainread.read_layer_fingerprint())
        self.assertEqual(row[1], len(domainread.READ_STATEMENTS))

    def test_a_struck_record_reapplies_as_a_diff(self):
        # The record struck to an older form, nothing
        # else touched: every view's deparsed
        # definition already stands, every panel's
        # source stands unreplaced — the apply runs
        # only its always-run statements and writes
        # the record back into agreement.
        self.db.execute(
            "UPDATE read_layer_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        report = domainread.apply_read_layer(self.db)
        self.assertFalse(report["standing"])
        self.assertLessEqual(report["executed"], 3)
        self.assertGreater(report["skipped"], report["executed"])
        self.db.execute("SELECT count(*) FROM standing_conditions")
        again = domainread.apply_read_layer(self.db)
        self.assertTrue(again["standing"])

    def test_a_panel_lost_under_an_agreeing_record(self):
        # The deferred refresh's ground (GR #1891): a
        # panel that does not stand at a cycle's moment
        # defers, and the re-application is what
        # recomposes it. A panel dropped while the
        # layer's record stands in agreement meets the
        # diff on the census's word, not the fast path,
        # and stands again.
        # The cascade stands in the drop (GR #2551):
        # the composition stands on the panels, so the
        # lost panel takes the composition and its
        # panel with it, and the diff recomposes all
        # three.
        self.db.execute(
            "DROP MATERIALIZED VIEW presentation_workers CASCADE")
        self.db.commit()
        report = domainread.apply_read_layer(self.db)
        self.assertFalse(report["standing"])
        self.assertIsNotNone(self.db.execute(
            "SELECT to_regclass('presentation_workers')"
        ).fetchone()[0])
        self.db.execute("SELECT count(*) FROM presentation_workers")
        again = domainread.apply_read_layer(self.db)
        self.assertTrue(again["standing"])

    def test_a_struck_view_is_the_act_replaced(self):
        # A view struck with everything the cascade
        # takes with it — its prepared panel, the
        # composed state view and its panel (the shape
        # a reshaping build's landing presents): the
        # diff finds each absent, replaces and rebuilds
        # exactly those, and the layer reads whole
        # again.
        self.db.execute(
            "DROP VIEW standing_corrections CASCADE")
        self.db.execute(
            "UPDATE read_layer_standings"
            " SET statements_hash = 'an-older-form'"
            " WHERE id = 1")
        self.db.commit()
        report = domainread.apply_read_layer(self.db)
        self.assertFalse(report["standing"])
        self.assertIsNotNone(self.db.execute(
            "SELECT to_regclass('standing_corrections')"
        ).fetchone()[0])
        self.assertIsNotNone(self.db.execute(
            "SELECT to_regclass('presentation_corrections')"
        ).fetchone()[0])
        self.db.execute("SELECT count(*) FROM standing_corrections")
        self.db.execute(
            "SELECT count(*) FROM presentation_corrections")
