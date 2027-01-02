from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part_replay:
    """GR #3216: the serve's replay route — the two
    bounded reads at /replay, in the state answer's
    envelope and marks discipline. The index leg
    answers moments and frame facts and nothing
    marked; the state leg answers the document as it
    stood at the stated moment, its direction supply
    gated on the periods record: the credentialed leg
    joins the texts only where the frame's own moment
    stands inside a recorded period, and the public
    leg never carries them. No conditional answer
    stands on either leg, and a malformed asking is
    refused in plain words."""

    def _stand_desk(self):
        self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk')")
        self.db.commit()

    def _receive(self, ref, body):
        from gameright.signal import domainingress

        route = domainingress.AuthorIngress(self.db)
        route.receive(ref, body)
        self.db.commit()
        return self.db.execute(
            "SELECT id, source_ref, body, flags FROM sanitized_texts"
            " WHERE source_ref = %s", (ref,)).fetchone()

    def _open_period(self):
        from gameright.signal.domainwrite import DomainWriter
        from gameright.signal.domainwrite.livestream import (
            ACTIVATION_ROUTE)

        return DomainWriter(self.db).livestream_open(ACTIVATION_ROUTE)

    def _now_iso(self):
        from datetime import datetime, timezone
        from urllib.parse import quote

        return quote(
            datetime.now(timezone.utc).isoformat(), safe="")

    def test_the_index_leg_answers_the_windows_moments(self):
        self._stand_desk()
        status, answer = self._request(
            "GET", "/replay?from=2020-01-01T00:00:00Z"
                   "&to=2999-01-01T00:00:00Z")
        self.assertEqual(status, 200)
        self.assertTrue(answer["moments"])
        frame = answer["frame"]
        self.assertIsNotNone(frame["record_from"])
        members = {row["member"] for row in frame["absent"]}
        self.assertIn("triggers", members)
        self.assertNotIn("texts", answer)

    def test_the_state_leg_answers_the_frame_at_the_moment(self):
        from datetime import datetime

        self._stand_desk()
        status, answer = self._request(
            "GET", f"/replay?at={self._now_iso()}")
        self.assertEqual(status, 200)
        # The frame's document stands in the state
        # answer's own shape, and its generation is
        # the stated moment itself — the frame is the
        # record as it stood then, versioned on then.
        self.assertIsInstance(answer["state"]["workers"], list)
        self.assertIsInstance(answer["state"]["issues"], list)
        generation = datetime.fromisoformat(
            answer["presentation"]["generation"])
        asked = datetime.now(generation.tzinfo)
        self.assertLess(
            abs((asked - generation).total_seconds()), 120)
        self.assertEqual(
            answer["replay"]["direction"], {"in_period": False})
        # The public leg carries no texts member,
        # whatever stands in the record.
        self.assertNotIn("texts", answer)

    def test_the_credentialed_leg_gates_its_texts_on_the_period(self):
        self._stand_desk()
        before = self._receive("GameRight#3216", "before the period")
        self._open_period()
        inside = self._receive("GameRight#3216-live", "inside it")
        status, answer = self._request(
            "GET", f"/replay?at={self._now_iso()}",
            headers=self._auth())
        self.assertEqual(status, 200)
        self.assertTrue(answer["replay"]["direction"]["in_period"])
        self.assertIn("texts", answer)
        carried = {row["id"] for row in answer["texts"]}
        self.assertIn(inside[0], carried)
        self.assertNotIn(before[0], carried)
        # A moment before the period stands outside
        # it: no member rides, and the frame says so.
        status, earlier = self._request(
            "GET", "/replay?at=2020-01-01T00:00:00Z",
            headers=self._auth())
        self.assertEqual(status, 200)
        self.assertFalse(earlier["replay"]["direction"]["in_period"])
        self.assertNotIn("texts", earlier)

    def test_the_route_refuses_a_malformed_asking_in_plain_words(self):
        self._stand_desk()
        for path in ("/replay",
                     "/replay?at=2999-01-01T00:00:00Z",
                     "/replay?at=2020-01-01T00:00:00",
                     "/replay?from=2020-01-02T00:00:00Z"
                     "&to=2020-01-01T00:00:00Z",
                     "/replay?from=soon&to=later"):
            status, answer = self._request("GET", path)
            self.assertEqual(status, 400, path)
            self.assertIn("error", answer)
