from statusprverifykit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, mcp, statusprverify


class DerivedServeTests(unittest.TestCase):
    """The enrollment derivation (issue #1812): the
    surface's chain door read from its own standing
    state — a deployment in the discovery place
    declaring an endpoint, and its serve answering.
    Every seam is stubbed or stood in a temp
    directory; no test touches a network or the real
    home."""

    def deployment(self, config=None, raw=None):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        directory = Path(tmp)
        if raw is not None:
            (directory / "deployment.json").write_text(raw)
        elif config is not None:
            (directory / "deployment.json").write_text(json.dumps(config))
        return directory

    def derive(self, directory, answers):
        original_dir = statusprverify.deployment._deployment_dir
        original_answers = statusprverify.deployment._serve_answers
        statusprverify.deployment._deployment_dir = lambda: directory
        statusprverify.deployment._serve_answers = lambda url: answers
        try:
            return statusprverify.verify.derived_serve()
        finally:
            statusprverify.deployment._deployment_dir = original_dir
            statusprverify.deployment._serve_answers = original_answers

    def test_the_env_names_the_deployment_directory(self):
        with mock.patch.dict(
            statusprverify.os.environ,
            {"GAMERIGHT_SIGNAL_DEPLOYMENT": "/somewhere/else"},
        ):
            self.assertEqual(
                statusprverify.deployment._deployment_dir(), Path("/somewhere/else")
            )

    def test_the_default_place_is_the_guided_forms(self):
        with mock.patch.dict(statusprverify.os.environ, {}, clear=True):
            self.assertEqual(
                statusprverify.deployment._deployment_dir(),
                Path.home() / "signal-deployment",
            )

    def test_the_endpoint_reads_host_and_port(self):
        directory = self.deployment({"host": "127.0.0.1", "port": 8790})
        self.assertEqual(
            statusprverify._deployment_endpoint(directory),
            "http://127.0.0.1:8790",
        )

    def test_the_endpoint_accepts_a_digit_string_port(self):
        directory = self.deployment({"host": "chain.local", "port": "8791"})
        self.assertEqual(
            statusprverify._deployment_endpoint(directory),
            "http://chain.local:8791",
        )

    def test_no_standing_deployment_names_no_endpoint(self):
        self.assertIsNone(statusprverify._deployment_endpoint(self.deployment()))
        self.assertIsNone(
            statusprverify._deployment_endpoint(self.deployment(raw="{no"))
        )
        self.assertIsNone(
            statusprverify._deployment_endpoint(
                self.deployment({"host": "127.0.0.1"})
            )
        )
        self.assertIsNone(
            statusprverify._deployment_endpoint(
                self.deployment({"port": 8790})
            )
        )

    def test_a_standing_deployment_whose_serve_answers_enrolls(self):
        directory = self.deployment({"host": "127.0.0.1", "port": 8790})
        self.assertEqual(self.derive(directory, True), "http://127.0.0.1:8790")

    def test_a_silent_serve_is_not_enrollment(self):
        directory = self.deployment({"host": "127.0.0.1", "port": 8790})
        self.assertIsNone(self.derive(directory, False))

    def test_no_deployment_is_not_enrollment(self):
        self.assertIsNone(self.derive(self.deployment(), True))

    def test_the_probe_reads_the_health_route(self):
        class Response:
            def __init__(self, body):
                self.body = body

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return self.body

        asked = []

        def fake_urlopen(url, timeout=None):
            asked.append(url)
            return Response(b'{"domain": {"tables_standing": 6}}')

        original = statusprverify.urllib.request.urlopen
        statusprverify.urllib.request.urlopen = fake_urlopen
        try:
            self.assertTrue(statusprverify.deployment._serve_answers("http://x:1"))
        finally:
            statusprverify.urllib.request.urlopen = original
        self.assertEqual(asked, ["http://x:1/health"])

    def test_the_probe_refuses_a_non_object_answer(self):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return b"[1, 2]"

        original = statusprverify.urllib.request.urlopen
        statusprverify.urllib.request.urlopen = (
            lambda url, timeout=None: Response()
        )
        try:
            self.assertFalse(statusprverify.deployment._serve_answers("http://x:1"))
        finally:
            statusprverify.urllib.request.urlopen = original
