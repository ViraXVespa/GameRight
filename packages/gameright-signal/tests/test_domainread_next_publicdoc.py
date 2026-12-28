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
