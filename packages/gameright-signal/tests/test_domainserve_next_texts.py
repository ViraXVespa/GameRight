from __future__ import annotations
from domainservekit import *  # noqa: F401,F403


class DomainServePostgres_part_next_texts:
    """GR #2422, slice C: the consumption — the
    author's-ingress route's stored gists reach the
    surfaces that read the signal, through the serve's
    credentialed state answer, under the livestream
    viewing state the reader states. The mode is a
    viewing state, not a switch (design/
    signal-livestream-mode.md): the read sets nothing
    and stores nothing, off means the answer carries
    no texts member at all, and the public leg — the
    bindings' member list, closed by their definitions
    (GR #2776) — never
    carries the bodies, whatever the read names."""

    def _receive_and_stand(self):
        """One of the Author's texts through the route,
        and movement standing beside it: the row the
        route wrote, read back from the layer itself,
        and a desk worker row — a text alone is not
        movement the generation reads (its grounds
        are workers, issues, pull requests, work
        records and wake entries), and a layer with
        no movement answers the state read not-ready
        by name (Step 6e), so the specimen stands the
        desk beside the text it carries."""
        from gameright.signal import domainingress

        route = domainingress.AuthorIngress(self.db)
        route.receive("GameRight#2422", "the run crashed 🤦")
        self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk')")
        row = self.db.execute(
            "SELECT id, source_ref, body, flags FROM sanitized_texts"
            " ORDER BY id DESC LIMIT 1").fetchone()
        self.db.commit()
        return row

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

    def test_the_stated_mode_carries_the_texts_and_the_unstated_carries_none(self):
        row = self._receive_and_stand()
        status, answer = self._request(
            "GET", "/state?livestream=on", headers=self._auth())
        self.assertEqual(status, 200)
        self.assertIn("texts", answer)
        self.assertEqual(len(answer["texts"]), 1)
        text = answer["texts"][0]
        self.assertEqual(text["id"], row[0])
        self.assertEqual(text["source_ref"], row[1])
        self.assertEqual(text["body"], row[2])
        self.assertEqual(text["flags"], list(row[3]))
        self.assertEqual(text["flags"], ["facepalm"])
        # The mode unstated, and stated in any other
        # form, leaves the answer without the member:
        # absent, not an empty list standing in its
        # place.
        for path in ("/state", "/state?livestream=off",
                     "/state?livestream=1"):
            status, answer = self._request(
                "GET", path, headers=self._auth())
            self.assertEqual(status, 200)
            self.assertNotIn("texts", answer)

    def test_the_public_leg_never_carries_the_texts(self):
        self._receive_and_stand()
        # The public leg answers from the read layer's
        # bindings (GR #2776): its member list is the
        # views', closed by their definitions, and no
        # texts member stands among them.
        status, answer = self._request("GET", "/state?livestream=on")
        self.assertEqual(status, 200)
        self.assertNotIn("texts", answer)
        self.assertNotIn("texts", answer["state"])
        # A public read naming the parameter behaves
        # exactly as one that does not: no switch stands
        # on the public read in any form.
        status, plain = self._request("GET", "/state")
        self.assertEqual(status, 200)
        self.assertEqual(set(answer), set(plain))
        self.assertEqual(set(answer["state"]), set(plain["state"]))

    def test_a_mode_on_read_is_not_answered_by_a_mode_off_validator(self):
        # The validator versions the prepared document,
        # not the mode-stated answer: a reader holding
        # the standing generation's tag from a mode-off
        # read is answered whole when it states the
        # mode on, and not-modified when it does not.
        self._receive_and_stand()
        status, headers, _answer = self._raw("/state", self._auth())
        self.assertEqual(status, 200)
        etag = headers.get("ETag")
        self.assertIsNotNone(etag)
        status, _headers, answer = self._raw(
            "/state?livestream=on",
            {**self._auth(), "If-None-Match": etag})
        self.assertEqual(status, 200)
        self.assertIn("texts", answer)
        status, _headers, _answer = self._raw(
            "/state", {**self._auth(), "If-None-Match": etag})
        self.assertEqual(status, 304)
