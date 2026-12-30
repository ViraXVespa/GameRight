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


if __name__ == "__main__":
    unittest.main()
