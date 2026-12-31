from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part_next_marks:
    """GR #2580, restated by GR #2776: the public
    read's censorship has an owner — the layer,
    exercised through its marks record. The public
    leg reads the layer's record at read time and
    withholds the marked titles over the answer's
    rows; no composition stands between the record
    and the read, so a record's change is the next
    read's censorship, and where no record stands
    the public read refuses by name rather than
    answer uncensored."""

    def _seed_marked_issue(self):
        """A marked repo's titled issue standing in the
        layer: the layer's own fixture form. No
        preparation stands between the fixture and
        the read (Step 6e): the read binds the views
        at the asking, so the row the fixture wrote
        is the read's own input — and an issue is
        movement the generation reads, so the state
        read answers over it."""
        repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'isekai-time') RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state)"
            " VALUES (%s, 7, 'the specimen title', 'open')",
            (repo,))
        self.db.commit()

    def _public_titles(self):
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 200)
        return [row.get("title")
                for row in answer["state"]["issues"]]

    def test_the_read_censors_under_the_record_at_read_time(self):
        # The card's specimen, in the read's form: the
        # layer's record marks the repo; the public
        # read withholds the title, and a second read —
        # no composition between them — withholds it
        # still: the record is the read's own input.
        from gameright.signal import domainread

        self._seed_marked_issue()
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/GameRight": False,
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        self.assertEqual(self._public_titles(), [""])
        self.assertEqual(self._public_titles(), [""])

    def test_the_record_unmarking_serves_the_title_whole(self):
        # GR #1471's term under the layer's record: a
        # repo the Author makes public leaves the marked
        # set at the next derivation, and the next read
        # serves the title whole — no recomposition
        # stands to wait for. The generation notice the
        # composition carried (GR #2580) stands in the
        # wake listener as the marks watch: the
        # record's movement publishes the generation
        # again, so the wake carries the standing
        # pages to the re-read.
        from gameright.signal import domainread
        from gameright.signal.publish.domain_serve_health import (
            LayerMarksWatch)

        self._seed_marked_issue()
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        self.assertEqual(self._public_titles(), [""])
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": False,
        }, read_at=2000.0)
        self.db.commit()
        watch = LayerMarksWatch()
        self.assertFalse(watch.changed(self.db))
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": False,
        }, read_at=3000.0)
        self.db.commit()
        self.assertTrue(watch.changed(self.db))
        self.assertEqual(self._public_titles(),
                         ["the specimen title"])

    def test_no_record_refuses_the_public_read_by_name(self):
        # The refusal at the seam, carried to the read:
        # the layer's record is gone (an un-adopted
        # layer's state, priced in the design) — the
        # public read refuses named rather than answer
        # uncensored, and no stored document stands to
        # fall back on: the composed document's table
        # does not stand in the layer at all.
        from gameright.signal import domainread

        self._seed_marked_issue()
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        self.assertEqual(self._public_titles(), [""])
        self.db.execute(
            "DELETE FROM presentation_privacy_marks")
        self.db.commit()
        self.assertIsNone(domainread.read_layer_marks(self.db))
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 503)
        self.assertIn("marks record does not stand",
                      answer["error"])
        self.assertIsNone(self.db.execute(
            "SELECT to_regclass('presentation_public_state')"
        ).fetchone()[0])
