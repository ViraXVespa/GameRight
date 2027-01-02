from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part_next_texts:
    """GR #2422, slice C, in the record's form (GR
    #3212, design statement 118): the consumption —
    the author's-ingress route's stored gists reach
    the surfaces that read the signal, through the
    serve's credentialed state answer, while a
    livestream period stands open in the record. The
    mode stands on the periods record alone — the
    Author's activation route its only writer, the
    serve's read deriving it at the asking: a period
    open carries the texts at or after its start, no
    period open carries none, and nothing in the read
    states the mode — the stated-viewing-state form
    (a `livestream=on` in the read's own query) stands
    retired whole, the parameter naming nothing. Off
    means the answer carries no texts member at all,
    and the public leg — the bindings' member list,
    closed by their definitions (GR #2776) — never
    carries the bodies, whatever stands open."""

    def _receive(self, ref, body):
        """One of the Author's texts through the route,
        read back from the layer itself."""
        from gameright.signal import domainingress

        route = domainingress.AuthorIngress(self.db)
        route.receive(ref, body)
        self.db.commit()
        return self.db.execute(
            "SELECT id, source_ref, body, flags FROM sanitized_texts"
            " WHERE source_ref = %s", (ref,)).fetchone()

    def _stand_desk(self):
        """Movement standing beside the texts: a desk
        worker row — a text alone is not movement the
        generation reads (its grounds are workers,
        issues, pull requests, work records and wake
        entries), and a layer with no movement answers
        the state read not-ready by name (Step 6e), so
        the specimen stands the desk beside the texts
        it carries."""
        self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk')")
        self.db.commit()

    def _open_period(self):
        from gameright.signal.domainwrite import DomainWriter
        from gameright.signal.domainwrite.livestream import (
            ACTIVATION_ROUTE)

        return DomainWriter(self.db).livestream_open(ACTIVATION_ROUTE)

    def _close_period(self):
        from gameright.signal.domainwrite import DomainWriter
        from gameright.signal.domainwrite.livestream import (
            ACTIVATION_ROUTE)

        return DomainWriter(self.db).livestream_close(ACTIVATION_ROUTE)

    def _raw(self, path, headers=None):
        import urllib.error
        import urllib.request

        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            headers=headers or {}, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return (response.status, response.headers,
                        self._json.loads(response.read().decode("utf-8")))
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8")
            return (err.code, err.headers,
                    self._json.loads(raw) if raw else {})

    def test_the_open_period_carries_its_texts_and_no_period_carries_none(self):
        before = self._receive("GameRight#3212", "before the period 🤦")
        self._stand_desk()
        # No period standing open: the answer carries
        # no member — unstated, and stated in the
        # retired parameter's form alike, the parameter
        # naming nothing in the read.
        for path in ("/state", "/state?livestream=on",
                     "/state?livestream=off", "/state?livestream=1"):
            status, answer = self._request(
                "GET", path, headers=self._auth())
            self.assertEqual(status, 200)
            self.assertNotIn("texts", answer)
        # The period opens through the activation
        # route, and a text lands inside it: the answer
        # carries that text — and not the one standing
        # before the period's start.
        self._open_period()
        inside = self._receive(
            "GameRight#3212-live", "inside the period 🤦")
        status, answer = self._request(
            "GET", "/state", headers=self._auth())
        self.assertEqual(status, 200)
        self.assertIn("texts", answer)
        self.assertEqual(len(answer["texts"]), 1)
        text = answer["texts"][0]
        self.assertEqual(text["id"], inside[0])
        self.assertEqual(text["source_ref"], inside[1])
        self.assertEqual(text["body"], inside[2])
        self.assertEqual(text["flags"], list(inside[3]))
        self.assertEqual(text["flags"], ["facepalm"])
        self.assertNotEqual(text["id"], before[0])
        # The close retires the carrying whole: the
        # row stands as the record, and the answer
        # carries no member again.
        self._close_period()
        status, answer = self._request(
            "GET", "/state", headers=self._auth())
        self.assertEqual(status, 200)
        self.assertNotIn("texts", answer)

    def test_the_public_leg_never_carries_the_texts(self):
        self._stand_desk()
        self._open_period()
        self._receive("GameRight#3212", "for the viewers 🤦")
        # The public leg answers from the read layer's
        # bindings (GR #2776): its member list is the
        # views', closed by their definitions, and no
        # texts member stands among them — a period
        # standing open changes nothing on this leg.
        status, answer = self._request("GET", "/state?livestream=on")
        self.assertEqual(status, 200)
        self.assertNotIn("texts", answer)
        self.assertNotIn("texts", answer["state"])
        # A public read naming the retired parameter
        # behaves exactly as one that does not: no
        # switch stands on the public read in any form.
        status, plain = self._request("GET", "/state")
        self.assertEqual(status, 200)
        self.assertEqual(set(answer), set(plain))
        self.assertEqual(set(answer["state"]), set(plain["state"]))

    def test_a_mode_on_read_is_not_answered_by_a_mode_off_validator(self):
        # The validator versions the prepared document,
        # not the periods record: a reader holding the
        # standing generation's tag from a mode-off
        # read is answered whole while a period stands
        # open, and not-modified when none does.
        self._stand_desk()
        self._receive("GameRight#3212", "before the period 🤦")
        status, headers, _answer = self._raw("/state", self._auth())
        self.assertEqual(status, 200)
        etag = headers.get("ETag")
        self.assertIsNotNone(etag)
        status, _headers, _answer = self._raw(
            "/state", {**self._auth(), "If-None-Match": etag})
        self.assertEqual(status, 304)
        self._open_period()
        self._receive("GameRight#3212-live", "inside the period 🤦")
        status, _headers, answer = self._raw(
            "/state", {**self._auth(), "If-None-Match": etag})
        self.assertEqual(status, 200)
        self.assertIn("texts", answer)
        self.assertEqual(len(answer["texts"]), 1)
