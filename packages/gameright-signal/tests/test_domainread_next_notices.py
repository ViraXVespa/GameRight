from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part21:
    # -- the notices record's composed read (GR #3027) --

    def _apply_design_schema(self):
        from gameright.doc.designdb import schema as design_schema

        design_schema.apply(self.db)
        self.db.commit()

    def test_the_composed_window_reads_both_records(self):
        # The desk's acceptance: the page's read
        # composes the two jurisdictions' records
        # into one stream — each notice with its
        # channel, its payload as fired, its moment,
        # and its source stated.
        self._apply_design_schema()
        self.db.execute(
            "SELECT record_notice('gameright_domain',"
            " '{\"table\":\"workers\",\"key\":\"gr-a\"}')")
        self.db.execute(
            "SELECT design.record_notice("
            " 'gameright_design',"
            " '{\"piece\":7,\"statement\":9}')")
        self.db.commit()
        page = domainread.read_page_state(self.db)
        rows = page["state"]["notices"]
        by_channel = {row["channel"]: row for row in rows}
        self.assertEqual(
            by_channel["gameright_domain"]["source"], "domain")
        self.assertEqual(
            by_channel["gameright_domain"]["payload"],
            '{"table":"workers","key":"gr-a"}')
        self.assertEqual(
            by_channel["gameright_design"]["source"], "design")
        self.assertEqual(
            by_channel["gameright_design"]["payload"],
            '{"piece":7,"statement":9}')
        self.assertIsNotNone(
            by_channel["gameright_design"]["fired_at"])

    def test_the_window_is_bounded_at_the_newest_two_hundred(self):
        # The read's cost is bounded by the window,
        # never by the stream's size: past two
        # hundred rows the tail is the newest two
        # hundred, newest first.
        for i in range(205):
            self.db.execute(
                "INSERT INTO notices (channel, payload,"
                " fired_at) VALUES ('gameright_domain',"
                " %s, clock_timestamp())", (f"row-{i}",))
        self.db.commit()
        page = domainread.read_page_state(self.db)
        rows = page["state"]["notices"]
        self.assertEqual(len(rows), 200)
        self.assertEqual(rows[0]["payload"], "row-204")
        self.assertEqual(rows[-1]["payload"], "row-5")

    def test_a_presentation_firing_lands_in_the_record(self):
        # The page's own wake is a firing like any
        # other: a write to a composed table lands
        # its presentation notice in the record, its
        # payload the table's name as fired.
        self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('gr-notice-seat', 'seat')")
        self.db.commit()
        rows = self.db.execute(
            "SELECT payload FROM notices"
            " WHERE channel = 'gameright_presentation'"
            " ORDER BY id").fetchall()
        self.assertIn(("workers",), rows)
