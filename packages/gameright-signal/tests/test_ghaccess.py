"""The GitHub access token component (GR #1586): the
standing classification over fixture gh answers, the
refusal the live readers raise when the access does not
stand, the registry seed carrying the component beside the
store and the serve, the setup route naming it in its own
step, and the command dispatched through the real CLI."""

from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.ghaccess import (  # noqa: E402
    COMPONENT, GitHubAccessRefused, run_gh, standing,
)
from gameright.signal.setup import SETUP_STEPS  # noqa: E402
from gameright.signal.typedstore import COMPONENT_SEED  # noqa: E402

R = "ViraXVespa/GameRight"

AUTH_OK = (
    "github.com\n"
    "  ✓ Logged in to github.com account ViraXVespa (keyring)\n"
    "  - Active account: true\n"
)


def scripted(answers):
    """A raw runner answering from a table keyed by the
    argv's joined form; an unscripted call fails the test
    by raising, so the probe's calls stand exactly as
    stated."""
    def raw(argv):
        key = " ".join(argv)
        if key not in answers:
            raise AssertionError(f"unscripted gh call: {key}")
        return answers[key]
    return raw


class StandingTests(unittest.TestCase):
    def test_standing_with_repos_read_back(self):
        raw = scripted({
            "gh auth status": (0, AUTH_OK, ""),
            f"gh api repos/{R}": (0, '{"full_name": "x"}', ""),
        })
        result = standing([R], raw=raw)
        self.assertTrue(result.ok)
        self.assertEqual(result.state, "standing")
        self.assertEqual(result.account, "ViraXVespa")
        self.assertEqual(result.repos_read, [R])
        self.assertIn("github-access-token: standing",
                      "\n".join(result.lines))

    def test_absent_when_no_gh_stands_on_the_host(self):
        def raw(argv):
            raise FileNotFoundError(argv[0])
        result = standing([R], raw=raw)
        self.assertFalse(result.ok)
        self.assertEqual(result.state, "absent")
        self.assertIn("no gh stands", "\n".join(result.lines))

    def test_absent_when_not_logged_in(self):
        raw = scripted({
            "gh auth status": (
                1, "",
                "You are not logged into any GitHub hosts. "
                "To log in, run: gh auth login"),
        })
        result = standing(raw=raw)
        self.assertEqual(result.state, "absent")
        self.assertIn("gh answered:", "\n".join(result.lines))

    def test_rejected_when_github_refuses_the_read(self):
        raw = scripted({
            "gh auth status": (0, AUTH_OK, ""),
            f"gh api repos/{R}": (1, "", "gh: Bad credentials (HTTP 401)"),
        })
        result = standing([R], raw=raw)
        self.assertEqual(result.state, "rejected")
        self.assertEqual(result.account, "ViraXVespa")
        self.assertIn(R, "\n".join(result.lines))

    def test_cannot_read_names_the_watched_repo(self):
        raw = scripted({
            "gh auth status": (0, AUTH_OK, ""),
            f"gh api repos/{R}": (1, "", "gh: Not Found (HTTP 404)"),
        })
        result = standing([R], raw=raw)
        self.assertEqual(result.state, "cannot-read")
        self.assertIn(R, "\n".join(result.lines))
        self.assertIn("scoped under", "\n".join(result.lines))


class RunGhTests(unittest.TestCase):
    def test_success_returns_stdout(self):
        raw = scripted({"gh api user": (0, '{"login": "x"}\n', "")})
        self.assertEqual(run_gh(["gh", "api", "user"], raw=raw),
                         '{"login": "x"}\n')

    def test_absent_access_refuses_in_plain_words(self):
        raw = scripted({
            "gh api user": (1, "", "You are not logged into any "
                                   "GitHub hosts. To log in, run: "
                                   "gh auth login"),
        })
        with self.assertRaises(GitHubAccessRefused) as caught:
            run_gh(["gh", "api", "user"], raw=raw)
        self.assertIn("github-access-token", str(caught.exception))
        self.assertIn("absent", str(caught.exception))

    def test_rejected_access_refuses_in_plain_words(self):
        raw = scripted({
            "gh api user": (1, "", "gh: Bad credentials (HTTP 401)"),
        })
        with self.assertRaises(GitHubAccessRefused) as caught:
            run_gh(["gh", "api", "user"], raw=raw)
        self.assertIn("rejected", str(caught.exception))

    def test_no_gh_on_the_host_refuses_as_absent(self):
        def raw(argv):
            raise FileNotFoundError(argv[0])
        with self.assertRaises(GitHubAccessRefused) as caught:
            run_gh(["gh", "api", "user"], raw=raw)
        self.assertIn("absent", str(caught.exception))

    def test_a_failure_that_is_not_the_access_passes_through(self):
        # A rate limit is the pool's state, not the token's:
        # the caller reads its own CalledProcessError,
        # unchanged by the component.
        raw = scripted({
            "gh api user": (1, "", "gh: API rate limit exceeded "
                                   "for user ID 1. (HTTP 403)"),
        })
        with self.assertRaises(subprocess.CalledProcessError):
            run_gh(["gh", "api", "user"], raw=raw)


class RecordTests(unittest.TestCase):
    def test_the_registry_seed_carries_the_component(self):
        seed = {name: kind for name, kind, _ in COMPONENT_SEED}
        self.assertEqual(seed.get(COMPONENT), "credential")
        names = [name for name, _, _ in COMPONENT_SEED]
        # Beside the store and the serve, as the acceptance
        # states the placement.
        self.assertLess(names.index("journal-store"),
                        names.index(COMPONENT))
        self.assertLess(names.index("signal-serve"),
                        names.index(COMPONENT))

    def test_the_setup_route_names_it_in_its_own_step(self):
        naming = [s for s in SETUP_STEPS
                  if "GitHub access token" in s]
        self.assertEqual(len(naming), 1)
        step = naming[0]
        self.assertIn("gameright signal gh-access", step)
        self.assertIn("server host", step)


class DispatchTests(unittest.TestCase):
    def test_gh_access_via_cli(self):
        # The command through the real CLI surface. The
        # host's standing is whatever it is where the suite
        # runs — standing, absent, or rejected — and the
        # dispatch's proof is the component's named state
        # standing in the output either way.
        from gameright.core import cli

        with tempfile.TemporaryDirectory() as tmp:
            stream = io.StringIO()
            cli.main(["signal", "gh-access"], stream=stream,
                     log_root=Path(tmp) / "_logs")
            out = stream.getvalue()
        self.assertIn("github-access-token:", out)
        self.assertTrue(
            any(state in out for state in
                ("standing", "absent", "rejected", "cannot-read")),
            out)


if __name__ == "__main__":
    unittest.main()
