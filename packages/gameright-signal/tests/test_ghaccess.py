"""The GitHub access token as its own component (GR #1586):
the one access boundary the package's live readers derive
through, the refusal that names the component and its state,
and the standing read that classifies the host's access.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
The gh seam is a fixture callable keyed by argv, in the
house's injectable-runner form; no test here touches a
network or reads a real credential.
"""

from __future__ import annotations

import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import ghaccess, github_live, mergeregen, privacy, sources_live  # noqa: E402
from gameright.signal.ghaccess import (  # noqa: E402
    GitHubAccessRefused, read_access, render_access, run_gh,
)
from gameright.signal.setup import SETUP_STEPS  # noqa: E402
from gameright.signal.typedstore import COMPONENT_SEED  # noqa: E402
from faketypedstorekit import FakeTypedStore  # noqa: E402

REPO = "ViraXVespa/GameRight"
OTHER = "ViraXVespa/DepthDriver"
AUTH_OK = (0, "", "github.com\n"
                  "  ✓ Logged in to github.com account ViraXVespa (keyring)\n"
                  "  - Active account: true\n")


def fixture_call(answers, default=(1, "", "gh: no fixture answer")):
    """A gh seam over canned answers, keyed by exact argv."""
    def call(argv):
        return answers.get(tuple(argv), default)
    return call


def standing_call(extra=None):
    answers = {
        ("gh", "auth", "status"): AUTH_OK,
        ("gh", "api", f"repos/{REPO}"): (0, "{}", ""),
        ("gh", "api", f"repos/{OTHER}"): (0, "{}", ""),
    }
    answers.update(extra or {})
    return fixture_call(answers)


class ClassificationTests(unittest.TestCase):
    def test_standing_with_watched_repos_read_back(self):
        read = read_access([REPO, OTHER], call=standing_call())
        self.assertEqual(read.state, "standing")
        self.assertEqual(read.account, "ViraXVespa")
        self.assertEqual(read.read_back, (REPO, OTHER))
        self.assertEqual(read.unreadable, ())
        line = render_access(read)[0]
        self.assertIn("github-access-token: standing", line)
        self.assertIn(REPO, line)

    def test_absent_with_no_gh_on_the_host(self):
        read = read_access([REPO], call=lambda argv: None)
        self.assertEqual(read.state, "absent")
        self.assertIn("absent", render_access(read)[0])

    def test_absent_when_not_logged_in(self):
        call = fixture_call({
            ("gh", "auth", "status"): (
                1, "",
                "You are not logged into any GitHub hosts. "
                "To log in, run: gh auth login\n"),
        })
        read = read_access([REPO], call=call)
        self.assertEqual(read.state, "absent")

    def test_rejected_on_a_401_repo_read(self):
        call = standing_call({
            ("gh", "api", f"repos/{REPO}"): (
                1, "", "gh: Bad credentials (HTTP 401)\n"),
        })
        read = read_access([REPO], call=call)
        self.assertEqual(read.state, "rejected")

    def test_cannot_read_names_the_repo_on_a_404(self):
        call = standing_call({
            ("gh", "api", f"repos/{OTHER}"): (
                1, "", "gh: Not Found (HTTP 404)\n"),
        })
        read = read_access([REPO, OTHER], call=call)
        self.assertEqual(read.state, "cannot-read")
        self.assertEqual(read.unreadable, (OTHER,))
        self.assertEqual(read.read_back, (REPO,))
        self.assertIn(OTHER, render_access(read)[0])


class RefusalTests(unittest.TestCase):
    def test_run_gh_returns_stdout_on_success(self):
        out = run_gh(["gh", "api", "user"],
                     call=fixture_call({("gh", "api", "user"): (0, "ok", "")}))
        self.assertEqual(out, "ok")

    def test_the_refusal_in_plain_words_on_an_absent_read(self):
        call = fixture_call({
            ("gh", "api", "user"): (
                1, "", "You are not logged into any GitHub hosts.\n"),
        })
        with self.assertRaises(GitHubAccessRefused) as caught:
            run_gh(["gh", "api", "user"], call=call)
        self.assertEqual(caught.exception.state, "absent")
        self.assertEqual(caught.exception.component, "github-access-token")
        self.assertIn("github-access-token", str(caught.exception))
        self.assertIn("absent", str(caught.exception))

    def test_the_refusal_in_plain_words_on_a_rejected_read(self):
        call = fixture_call({
            ("gh", "api", "user"): (1, "", "gh: Bad credentials (HTTP 401)\n"),
        })
        with self.assertRaises(GitHubAccessRefused) as caught:
            run_gh(["gh", "api", "user"], call=call)
        self.assertEqual(caught.exception.state, "rejected")
        self.assertIn("rejected", str(caught.exception))

    def test_a_missing_gh_is_the_absent_refusal(self):
        with self.assertRaises(GitHubAccessRefused) as caught:
            run_gh(["gh", "api", "user"], call=lambda argv: None)
        self.assertEqual(caught.exception.state, "absent")

    def test_a_non_access_failure_passes_through_as_called_process_error(self):
        call = fixture_call({
            ("gh", "api", "user"): (
                1, "", "gh: API rate limit exceeded for user ID 1.\n"),
        })
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            run_gh(["gh", "api", "user"], call=call)
        self.assertNotIsInstance(caught.exception, GitHubAccessRefused)
        self.assertEqual(caught.exception.returncode, 1)


class DelegationTests(unittest.TestCase):
    """The four standing runners derive through the one
    boundary: each module's own default runner is run_gh."""

    def test_the_adapter_poll_source_delegates(self):
        with mock.patch.object(github_live.source, "run_gh", return_value="{}") as fake:
            self.assertEqual(github_live._subprocess_runner(["gh", "api", "x"]), "{}")
        fake.assert_called_once_with(["gh", "api", "x"])

    def test_the_reconciler_live_source_delegates(self):
        with mock.patch.object(sources_live.github, "run_gh", return_value='[{"n": 1}]') as fake:
            self.assertEqual(sources_live._gh_json(["repos/x/issues"]), [{"n": 1}])
        fake.assert_called_once_with(
            ["gh", "api", "--paginate", "repos/x/issues"])

    def test_the_merge_trigger_resolution_delegates(self):
        with mock.patch.object(mergeregen, "run_gh", return_value="{}") as fake:
            self.assertEqual(mergeregen._gh_runner(["gh", "api", "x"]), "{}")
        fake.assert_called_once_with(["gh", "api", "x"])

    def test_the_privacy_derivation_delegates(self):
        with mock.patch.object(privacy.marks, "run_gh", return_value="true\n") as fake:
            self.assertEqual(privacy.derive_marks([REPO]), {REPO: True})
        fake.assert_called_once_with(
            ["gh", "api", f"repos/{REPO}", "--jq", ".private"])


class RegistryAndSetupTests(unittest.TestCase):
    def test_the_seed_carries_the_component_beside_the_store_and_the_serve(self):
        names = [name for name, _kind, _detail in COMPONENT_SEED]
        self.assertIn("github-access-token", names)
        kinds = {name: kind for name, kind, _detail in COMPONENT_SEED}
        self.assertEqual(kinds["github-access-token"], "credential")
        self.assertLess(names.index("journal-store"),
                        names.index("github-access-token"))
        self.assertLess(names.index("signal-serve"),
                        names.index("github-access-token"))

    def test_a_seeded_store_carries_the_component_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = FakeTypedStore()
            store.seed_components()
            rows = {row["name"]: row for row in store.components()}
        self.assertIn("github-access-token", rows)
        self.assertEqual(rows["github-access-token"]["kind"], "credential")

    def test_the_setup_route_names_the_token_in_exactly_one_step(self):
        naming = [step for step in SETUP_STEPS if "gh-access" in step]
        self.assertEqual(len(naming), 1)
        self.assertIn("gameright signal gh-access", naming[0])
        self.assertIn("GitHub access token", naming[0])


class CliDispatchTests(unittest.TestCase):
    def test_the_command_dispatched_through_the_real_cli(self):
        from gameright.core import cli

        with tempfile.TemporaryDirectory() as tmp:
            stream = io.StringIO()
            cli.main(["signal", "gh-access"], stream=stream,
                     log_root=Path(tmp))
        out = stream.getvalue()
        self.assertRegex(
            out, r"github-access-token: (standing|absent|rejected|cannot-read)")


if __name__ == "__main__":
    unittest.main()
