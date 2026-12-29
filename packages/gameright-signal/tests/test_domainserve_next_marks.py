from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part_next_marks:
    """GR #2580: the public document's composition has
    an owner — the layer, exercised through its marks
    record. The composer reads the layer's record at
    compose time; a serve stood against the layer
    composes the record's censorship whatever its own
    standing, and where the record does not stand the
    composer does not compose over a standing
    document."""

    def _seed_marked_issue(self):
        """A marked repo's titled issue standing in the
        prepared state: the layer's own fixture form,
        then the refresh that prepares it."""
        from gameright.signal import domainread

        repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'isekai-time') RETURNING id"
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO issues (repository_id, number, title, state)"
            " VALUES (%s, 7, 'the specimen title', 'open')",
            (repo,))
        self.db.commit()
        domainread.refresh_presentation(self.db)
        self.db.commit()

    def _public_titles(self):
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 200)
        return [row.get("title")
                for row in answer["state"]["issues"]]

    def test_a_serve_cannot_uncompose_the_layers_document(self):
        # The card's specimen: the layer's record marks
        # the repo; one serve composes, and a second
        # serve stood against the same layer — carrying
        # no marks of its own into the composition, as
        # every serve now stands — composes after it.
        # The served public read withholds the marked
        # repo's title throughout.
        from gameright.signal import domainread
        from gameright.signal.publish.domain_serve_health import (
            PublicDocumentComposer)

        self._seed_marked_issue()
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/GameRight": False,
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        PublicDocumentComposer().compose(
            self.db, {"deferred": False})
        self.db.commit()
        self.assertEqual(self._public_titles(), [""])
        PublicDocumentComposer().compose(
            self.db, {"deferred": False})
        self.db.commit()
        self.assertEqual(self._public_titles(), [""])

    def test_the_record_unmarking_serves_the_title_whole(self):
        # GR #1471's term under the layer's record: a
        # repo the Author makes public leaves the marked
        # set at the next derivation, the record's change
        # reports changed, and the recomposition serves
        # the title whole — no data cure.
        from gameright.signal import domainread
        from gameright.signal.publish.domain_serve_health import (
            PublicDocumentComposer)

        self._seed_marked_issue()
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        composer = PublicDocumentComposer()
        composer.compose(self.db, {"deferred": False})
        self.db.commit()
        self.assertEqual(self._public_titles(), [""])
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": False,
        }, read_at=2000.0)
        self.db.commit()
        self.assertTrue(composer.marks_changed(self.db))
        composer.compose(self.db, {"deferred": False})
        self.db.commit()
        self.assertEqual(self._public_titles(),
                         ["the specimen title"])

    def test_no_record_composes_nothing_over_a_standing_document(self):
        # The refusal at the seam: the document stands
        # composed under the record; the record is then
        # gone (an un-adopted layer's state, priced in
        # the design) — a composition in that state
        # stores nothing, and the served read keeps the
        # standing document's censorship.
        from gameright.signal import domainread
        from gameright.signal.publish.domain_serve_health import (
            PublicDocumentComposer)

        self._seed_marked_issue()
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/isekai-time": True,
        }, read_at=1000.0)
        self.db.commit()
        PublicDocumentComposer().compose(
            self.db, {"deferred": False})
        self.db.commit()
        standing = domainread.read_public_state(self.db)
        self.db.execute(
            "DELETE FROM presentation_privacy_marks")
        self.db.commit()
        self.assertIsNone(domainread.read_layer_marks(self.db))
        PublicDocumentComposer().compose(
            self.db, {"deferred": False})
        self.db.commit()
        self.assertEqual(
            domainread.read_public_state(self.db), standing)
        self.assertEqual(self._public_titles(), [""])
