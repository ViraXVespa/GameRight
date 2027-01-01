"""The surface credential's provisioned secret (GR #2464):
the configuration may carry the App's client_secret on the
device leg, and the refresh grant sends it when it stands
— the grant whose refusal, for want of that field, killed
every enrolment at its first refresh. The secret values
here are dummies in the secret's shape, named as such."""
import io
import json
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import surfacecredential as cred

DUMMY_SECRET = "dummy-client-secret-in-shape"


def _config(**over):
    config = {"surface": "specimen", "serve_url": "http://serve",
              "credential": cred.GITHUB_DEVICE, "client_id": "Iv1.specimen"}
    config.update(over)
    return config


class ValidateTests(unittest.TestCase):
    def test_a_device_configuration_may_carry_the_secret(self):
        config = _config(client_secret=DUMMY_SECRET)
        self.assertIs(cred.validate(config), config)

    def test_a_device_configuration_without_it_stands_as_it_always_has(self):
        config = _config()
        self.assertIs(cred.validate(config), config)

    def test_an_empty_secret_is_refused(self):
        with self.assertRaises(cred.CredentialProblem):
            cred.validate(_config(client_secret="  "))

    def test_a_cloud_configuration_carrying_one_is_refused(self):
        config = _config(credential=cred.CLOUD_OIDC, client_secret=DUMMY_SECRET)
        del config["client_id"]
        with self.assertRaises(cred.CredentialProblem) as caught:
            cred.validate(config)
        self.assertIn("cloud-oidc", str(caught.exception))


class RefreshTests(unittest.TestCase):
    def _run_refresh(self, config):
        sent = []

        def opener(request, timeout=None):
            sent.append(urllib.parse.parse_qs(request.data.decode()))
            return io.BytesIO(json.dumps(
                {"access_token": "ghu_new", "expires_in": 100,
                 "refresh_token": "ghr_new"}).encode())

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "specimen.json"
            cred.write_private(path, config)
            cred.write_private(cred.credential_path(path),
                               {"access_token": "ghu_old", "expires_at": 1.0,
                                "refresh_token": "ghr_old"})
            token = cred._github_token(path, config, opener, clock=lambda: 50.0)
        self.assertEqual(token, "ghu_new")
        return sent[0]

    def test_the_refresh_sends_the_secret_when_it_stands(self):
        fields = self._run_refresh(_config(client_secret=DUMMY_SECRET))
        self.assertEqual(fields["grant_type"], ["refresh_token"])
        self.assertEqual(fields["refresh_token"], ["ghr_old"])
        self.assertEqual(fields["client_secret"], [DUMMY_SECRET])

    def test_the_refresh_without_it_sends_the_old_form(self):
        fields = self._run_refresh(_config())
        self.assertEqual(fields["grant_type"], ["refresh_token"])
        self.assertNotIn("client_secret", fields)



import urllib.request

from gameright.core import surfacecredential


SERVE = "https://vincentv-laptop.tail34b98c.ts.net"
RUNTIME = {"HTTPS_PROXY": "http://proxy.example:3128"}


class TunnelProxyTests(unittest.TestCase):
    def test_the_runtime_proxy_derives_its_tailnet_form(self):
        self.assertEqual(
            surfacecredential.tunnel_proxy(RUNTIME),
            "http://proxy.example:3130")

    def test_the_address_stands_whole_but_for_its_port(self):
        env = {"HTTPS_PROXY": "http://reader:secret@proxy.example:3128"}
        self.assertEqual(
            surfacecredential.tunnel_proxy(env),
            "http://reader:secret@proxy.example:3130")

    def test_the_lowercase_name_answers_too(self):
        env = {"https_proxy": "http://proxy.example:3128"}
        self.assertEqual(
            surfacecredential.tunnel_proxy(env),
            "http://proxy.example:3130")

    def test_no_proxy_named_derives_nothing(self):
        self.assertIsNone(surfacecredential.tunnel_proxy({}))
        self.assertIsNone(surfacecredential.tunnel_proxy({"HTTPS_PROXY": ""}))

    def test_a_proxy_at_any_other_port_derives_nothing(self):
        env = {"HTTPS_PROXY": "http://proxy.example:8080"}
        self.assertIsNone(surfacecredential.tunnel_proxy(env))

    def test_a_proxy_without_a_port_derives_nothing(self):
        env = {"HTTPS_PROXY": "http://proxy.example"}
        self.assertIsNone(surfacecredential.tunnel_proxy(env))


class RouteForTests(unittest.TestCase):
    def test_a_tailnet_serve_under_the_runtime_proxy_routes(self):
        self.assertEqual(
            surfacecredential.route_for(SERVE + "/state", RUNTIME),
            "http://proxy.example:3130")

    def test_a_tailnet_name_without_the_proxy_does_not_route(self):
        self.assertIsNone(surfacecredential.route_for(SERVE + "/state", {}))

    def test_a_public_name_never_routes(self):
        self.assertIsNone(
            surfacecredential.route_for("https://example.com/state", RUNTIME))

    def test_a_local_serve_never_routes(self):
        self.assertIsNone(
            surfacecredential.route_for("http://127.0.0.1:8790/state", RUNTIME))


class OpenerForTests(unittest.TestCase):
    def test_the_default_stands_where_no_route_derives(self):
        self.assertIs(
            surfacecredential.opener_for("http://127.0.0.1:8790/state", RUNTIME),
            urllib.request.urlopen)
        self.assertIs(
            surfacecredential.opener_for(SERVE + "/state", {}),
            urllib.request.urlopen)

    def test_a_routed_serve_opens_through_the_tailnet_proxy(self):
        opener = surfacecredential.opener_for(SERVE + "/state", RUNTIME)
        self.assertIsNot(opener, urllib.request.urlopen)
        director = opener.__self__
        handlers = [
            h for h in director.handlers
            if isinstance(h, urllib.request.ProxyHandler)]
        self.assertEqual(len(handlers), 1)
        self.assertEqual(
            handlers[0].proxies,
            {"http": "http://proxy.example:3130",
             "https": "http://proxy.example:3130"})


if __name__ == "__main__":
    unittest.main()
