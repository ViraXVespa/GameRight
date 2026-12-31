from foundkit import *  # noqa: F401,F403
import io
import json
import os
import unittest
import urllib.error
from unittest import mock
from gameright.core.found import GhLedger, GhLedgerError


class _Response:
    def __init__(self, payload):
        self._raw = json.dumps(payload).encode() if payload is not None else b""
        self.headers = {}

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _http_error(code, body=b"nope"):
    return urllib.error.HTTPError(
        "https://api.github.com/x", code, "err", {}, io.BytesIO(body)
    )


class ConstructionTests(unittest.TestCase):
    def test_the_token_is_read_at_construction(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok-primary"}, clear=True):
            home = GhLedger("owner/repo")
        self.assertEqual(home.token, "tok-primary")
        self.assertEqual(home.api, "https://api.github.com")

    def test_the_fallback_token_and_api_root_read(self):
        env = {"GH_TOKEN": "tok-fallback", "GITHUB_API_URL": "https://ghe.example/api/v3/"}
        with mock.patch.dict(os.environ, env, clear=True):
            home = GhLedger("owner/repo")
        self.assertEqual(home.token, "tok-fallback")
        self.assertEqual(home.api, "https://ghe.example/api/v3")

    def test_no_token_raises_the_classified_error_at_construction(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(GhLedgerError) as caught:
                GhLedger("owner/repo")
        self.assertIsNone(caught.exception.status)
        self.assertIsNone(caught.exception.method)
        self.assertIsInstance(caught.exception, RuntimeError)


class TransportTests(unittest.TestCase):
    def setUp(self):
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok-secret"}, clear=True):
            self.home = GhLedger("owner/repo")

    def test_the_request_carries_the_token_and_the_answer_decodes(self):
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen["auth"] = req.headers.get("Authorization")
            seen["method"] = req.method
            return _Response({"login": "vira"})

        with mock.patch("urllib.request.urlopen", fake_urlopen):
            self.assertEqual(self.home.account_login(), "vira")
        self.assertEqual(seen["auth"], "Bearer tok-secret")
        self.assertEqual(seen["method"], "GET")

    def test_an_http_failure_raises_classified_and_never_carries_the_token(self):
        def fake_urlopen(req, timeout=None):
            raise _http_error(403, b"rate limited")

        with mock.patch("urllib.request.urlopen", fake_urlopen):
            with self.assertRaises(GhLedgerError) as caught:
                self.home.board_labels()
        exc = caught.exception
        self.assertEqual((exc.method, exc.status), ("GET", 403))
        self.assertEqual(exc.path, "/repos/owner/repo/labels")
        self.assertTrue(
            str(exc).startswith(
                "GitHub GET /repos/owner/repo/labels failed: HTTP 403"
            )
        )
        self.assertNotIn("tok-secret", str(exc))

    def test_a_delete_404_returns_quietly(self):
        def fake_urlopen(req, timeout=None):
            raise _http_error(404)

        with mock.patch("urllib.request.urlopen", fake_urlopen):
            self.assertEqual(
                self.home._req("DELETE", "/repos/owner/repo/issues/1/labels/x"),
                (None, {}),
            )

    def test_a_transport_failure_propagates_uncaught(self):
        def fake_urlopen(req, timeout=None):
            raise urllib.error.URLError("down")

        with mock.patch("urllib.request.urlopen", fake_urlopen):
            with self.assertRaises(urllib.error.URLError):
                self.home.board_labels()

    def test_pagination_folds_until_a_short_page(self):
        pages = []

        def fake_req(method, path, body=None, params=None):
            pages.append(params["page"])
            if params["page"] == 1:
                return list(range(100)), {}
            return [100, 101, 102], {}

        self.home._req = fake_req
        self.assertEqual(len(self.home._pages("/repos/owner/repo/issues")), 103)
        self.assertEqual(pages, [1, 2])


if __name__ == "__main__":
    unittest.main()
