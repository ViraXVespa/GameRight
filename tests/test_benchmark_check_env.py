"""benchmark check-env verifies the topology its protocol claims
(issue #568, setup-test round 2 Trace R).

state/benchmarks/README.md states the with-arm verification includes the
install topology: the `gameright` executable on PATH resolves —
through any symlinks — to a path inside the run's own environment
(benchmarks/work/<subject-id>/run-env/), and the version it answers
with is the pinned version. The shipped check-env verified presence
and the MCP round-trip only, and returned OK for an unrelated venv
in a tree with no run environment at all. These tests pin every
class the fix names: the correct environment at the pinned version
passes; a sibling environment, a system install, and a dev checkout
each fail on placement; a version mismatch fails on the version; a
tree with no run environment fails outright; a with arm named
without its subject refuses plainly; and the WITHOUT arm fails when
the CLI on PATH resolves into a run environment. The MCP half is
the probe's evidence (issue #480) and is stubbed here with a canned
bundle — these tests pin the topology half that composes with it.
Fixture CLIs are tiny shell scripts in a temp work area; no real
install is touched.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PY = ROOT / "benchmarks" / "runner" / "runner.py"

SUBJECT = "microverse"  # the runner's table pins 0.2.5 for it
PIN = "0.2.5"


def _load_runner():
    spec = importlib.util.spec_from_file_location("benchmark_runner_env",
                                                  RUNNER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _evidence_bundle() -> dict:
    """A canned attach-evidence bundle in mcpprobe's shape, so the
    passing topology case can run check-env's MCP half without a
    real server."""
    return {
        "server_command": "gameright doc mcp",
        "server_name": "gameright",
        "server_version": PIN,
        "protocol_version": "2025-03-26",
        "catalog_count": 11,
        "surface_shape": "roots-actions",
        "call_tool": "gameright_doc",
        "call_op": "changelog",
        "call_arguments": {"op": "changelog", "action": "check"},
        "call_result": "RESULT PASS",
        "call_result_sha256": "0" * 64,
        "call_result_bytes": 11,
        "mechanism": "stdio direct attach",
    }


def _fake_cli(path: Path, version: str) -> Path:
    """A stand-in `gameright` executable answering --version."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "#!/bin/sh\n"
        f"if [ \"$1\" = \"--version\" ]; then echo 'gameright {version}'; "
        "exit 0; fi\n"
        "exit 0\n",
        encoding="utf-8",
    )
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


class CheckEnvTopologyTests(unittest.TestCase):
    def setUp(self):
        self.runner = _load_runner()
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name) / "work"
        self.run_env = self.work / SUBJECT / "run-env"
        self.run_cli = _fake_cli(self.run_env / "bin" / "gameright", PIN)

    def tearDown(self):
        self.tmp.cleanup()

    def _check(self, arm: str, cli, subject=SUBJECT, expected=None,
               mcp_ok=True) -> tuple[int, str]:
        args = mock.Mock()
        args.arm = arm
        args.subject = subject
        args.expected_version = expected
        args.mcp_server = None
        args.work_root = self.work
        probe = mock.Mock(return_value=_evidence_bundle())
        if not mcp_ok:
            probe = mock.Mock(side_effect=self.runner.mcpprobe.ProbeError(
                "no attach"))
        out = io.StringIO()
        with mock.patch.object(self.runner.shutil, "which",
                               return_value=cli):
            with mock.patch.object(self.runner.mcpprobe, "probe_mcp",
                                   probe):
                with contextlib.redirect_stdout(out):
                    code = self.runner.cmd_check_env(args)
        return code, out.getvalue()

    # -- the passing classes -------------------------------------

    def test_correct_env_and_version_passes(self):
        code, out = self._check("with-simple", str(self.run_cli))
        self.assertEqual(code, 0)
        self.assertIn("inside the run's own environment", out)
        self.assertIn(f"pinned version {PIN}", out)
        self.assertIn("MCP verified", out)

    def test_symlink_into_run_env_passes(self):
        # PATH carries a shim elsewhere that links into the run
        # environment: resolution follows the symlink, so it passes.
        shim = Path(self.tmp.name) / "shim" / "gameright"
        shim.parent.mkdir(parents=True)
        shim.symlink_to(self.run_cli)
        code, out = self._check("with-full", str(shim))
        self.assertEqual(code, 0)
        self.assertIn("inside the run's own environment", out)

    def test_run_declared_version_overrides_the_subject_pin(self):
        # A run that re-pins declares its version: the CLI at the
        # declared version passes; the subject pin would fail it.
        declared = _fake_cli(self.run_env / "bin" / "gameright", "0.3.0")
        code, _ = self._check("with-simple", str(declared),
                              expected="0.3.0")
        self.assertEqual(code, 0)
        code, out = self._check("with-simple", str(declared))
        self.assertEqual(code, 1)
        self.assertIn(PIN, out)

    # -- the placement failures ----------------------------------

    def test_sibling_env_fails(self):
        sibling = _fake_cli(
            self.work / SUBJECT / "sibling-env" / "bin" / "gameright",
            PIN)
        code, out = self._check("with-simple", str(sibling))
        self.assertEqual(code, 1)
        self.assertIn("outside the run's own environment", out)
        self.assertIn("sibling environment", out)

    def test_system_install_fails(self):
        system = _fake_cli(
            Path(self.tmp.name) / "usr" / "bin" / "gameright", PIN)
        code, out = self._check("with-simple", str(system))
        self.assertEqual(code, 1)
        self.assertIn("outside the run's own environment", out)
        self.assertIn("system install", out)

    def test_dev_checkout_fails(self):
        checkout = _fake_cli(
            Path(self.tmp.name) / "checkout" / ".venv" / "bin"
            / "gameright", PIN)
        code, out = self._check("with-full", str(checkout))
        self.assertEqual(code, 1)
        self.assertIn("outside the run's own environment", out)
        self.assertIn("dev checkout", out)

    def test_symlink_out_of_run_env_fails(self):
        # The PATH entry sits inside the run environment but is a
        # symlink out of it: resolution, not the PATH entry, decides.
        elsewhere = _fake_cli(
            Path(self.tmp.name) / "elsewhere" / "gameright", PIN)
        link = self.run_env / "bin" / "gameright"
        link.unlink()
        link.symlink_to(elsewhere)
        code, out = self._check("with-simple", str(link))
        self.assertEqual(code, 1)
        self.assertIn("outside the run's own environment", out)

    # -- the version failure --------------------------------------

    def test_version_mismatch_fails(self):
        wrong = _fake_cli(self.run_env / "bin" / "gameright", "0.3.1")
        code, out = self._check("with-simple", str(wrong))
        self.assertEqual(code, 1)
        self.assertIn("answers with version 0.3.1", out)
        self.assertIn(f"pins {PIN}", out)

    # -- the trace's own demonstration ----------------------------

    def test_no_run_environment_fails(self):
        # Trace R's setup: PATH at an unrelated venv, in a tree with
        # no run environment at all. Presence is not verification.
        self.run_env.rename(self.work / SUBJECT / "not-a-run-env")
        unrelated = _fake_cli(
            Path(self.tmp.name) / "test-project" / ".venv" / "bin"
            / "gameright", PIN)
        code, out = self._check("with-simple", str(unrelated))
        self.assertEqual(code, 1)
        self.assertIn("no run environment", out)

    def test_with_arm_without_subject_refuses_plainly(self):
        code, out = self._check("with-simple", str(self.run_cli),
                                subject=None)
        self.assertEqual(code, 1)
        self.assertIn("no --subject given", out)

    def test_missing_cli_still_fails(self):
        code, out = self._check("with-boot", None, subject="attrs-boot")
        self.assertEqual(code, 1)
        self.assertIn("CLI not on PATH", out)

    # -- the WITHOUT arm, symmetrically ----------------------------

    def test_without_arm_with_run_env_cli_fails(self):
        code, out = self._check("without", str(self.run_cli))
        self.assertEqual(code, 1)
        self.assertIn("resolves into the run environment", out)

    def test_without_arm_with_any_cli_fails(self):
        other = _fake_cli(
            Path(self.tmp.name) / "usr" / "bin" / "gameright", PIN)
        code, out = self._check("without", str(other))
        self.assertEqual(code, 1)
        self.assertIn("WITHOUT arm contaminated", out)

    def test_without_arm_absent_cli_passes(self):
        code, out = self._check("without", None)
        self.assertEqual(code, 0)
        self.assertIn("CLI absent — OK for WITHOUT", out)

    # -- the CLI surface -------------------------------------------

    def test_check_env_argparse_accepts_subject_and_expected_version(self):
        argv = ["runner.py", "--work-root", str(self.work), "check-env",
                "--subject", SUBJECT, "--arm", "with-simple",
                "--expected-version", PIN]
        with mock.patch.object(sys, "argv", argv):
            with mock.patch.object(self.runner.shutil, "which",
                                   return_value=str(self.run_cli)):
                with mock.patch.object(self.runner.mcpprobe,
                                       "probe_mcp",
                                       return_value=_evidence_bundle()):
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        code = self.runner.main()
        self.assertEqual(code, 0)
        self.assertIn("inside the run's own environment",
                      out.getvalue())


if __name__ == "__main__":
    unittest.main()
