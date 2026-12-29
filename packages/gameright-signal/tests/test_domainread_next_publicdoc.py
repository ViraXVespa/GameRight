from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
from gameright.signal import domainread  # noqa: E402


class DomainReadPostgres_part12:
    def test_the_public_document_stands_empty_until_composed(self):
        # GR #2420, slice 3: the maintained projection's
        # table stands with the read layer, and no public
        # document answers until a composition stores one.
        row = self.db.execute(
            "SELECT to_regclass('presentation_public_state')"
        ).fetchone()
        self.assertEqual(row[0], "presentation_public_state")
        self.assertIsNone(domainread.read_public_state(self.db))

    def test_the_public_document_round_trips_and_replaces_whole(self):
        document = {
            "envelope": "signaling-state/1",
            "state": {"issues": [], "workers": []},
            "presentation": {"generation": 41},
        }
        domainread.store_public_state(self.db, 41, document)
        self.db.commit()
        self.assertEqual(domainread.read_public_state(self.db), document)

        replacement = {
            "envelope": "signaling-state/1",
            "state": {"issues": [{"id": 1}], "workers": []},
            "presentation": {"generation": 42},
        }
        domainread.store_public_state(self.db, 42, replacement)
        self.db.commit()
        self.assertEqual(domainread.read_public_state(self.db), replacement)
        row = self.db.execute(
            "SELECT generation FROM presentation_public_state"
            " WHERE panel = 'state'"
        ).fetchone()
        self.assertEqual(row[0], 42)
        count = self.db.execute(
            "SELECT count(*) FROM presentation_public_state"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_the_read_layer_still_stands_after_the_public_table(self):
        report = domainread.apply_read_layer(self.db)
        self.assertTrue(report["standing"])

    def test_no_layer_marks_record_stands_before_a_derivation(self):
        # GR #2580: the layer's marks record is the
        # derivation's to write — a layer no derivation
        # has written reads as no record, never as an
        # empty one.
        row = self.db.execute(
            "SELECT to_regclass('presentation_privacy_marks')"
        ).fetchone()
        self.assertEqual(row[0], "presentation_privacy_marks")
        self.assertIsNone(domainread.read_layer_marks(self.db))

    def test_the_layer_marks_record_round_trips_and_replaces_whole(self):
        # Every repo the derivation read stands on the
        # record, in the marks file's own form; a later
        # derivation replaces the record whole — a repo
        # made public leaves the marked set, and a repo
        # no longer read leaves the record.
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/GameRight": False,
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        marks, read_at = domainread.read_layer_marks(self.db)
        self.assertEqual(read_at, 1000.0)
        self.assertTrue(marks.marks_repo("ViraXVespa/isekai-time"))
        self.assertFalse(marks.marks_repo("ViraXVespa/GameRight"))
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": False,
        }, read_at=2000.0)
        self.db.commit()
        marks, read_at = domainread.read_layer_marks(self.db)
        self.assertEqual(read_at, 2000.0)
        self.assertFalse(marks)
        count = self.db.execute(
            "SELECT count(*) FROM presentation_privacy_marks"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_an_all_public_derivation_leaves_a_standing_record(self):
        # The record stands with empty marks — the form
        # that tells a derived layer from an underived
        # one at the composer's refusal seam.
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/GameRight": False,
        }, read_at=3000.0)
        self.db.commit()
        standing = domainread.read_layer_marks(self.db)
        self.assertIsNotNone(standing)
        marks, read_at = standing
        self.assertFalse(marks)
        self.assertEqual(read_at, 3000.0)
