from __future__ import annotations
from clidispatchkit import _run
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from gameright.signal.commands import advance as advance_mod


TARGET = "a" * 40
BEFORE = "b" * 40
JOB = "20270101-000000-advance-the-signal-deployment-zzzz"


def _log(begin="2027-01-01T00:00:00.0000000-06:00",
         started="2027-01-01T00:00:20.0000000-06:00",
         pull=None, head=None, state="200 260697 0.912",
         fail=None):
    """One finished job's log in the runner's own
    shape: its header, the act's marker lines (with
    the adoption's own verdict line among them), and
    its footer."""
    pull = pull if pull is not None else f"{BEFORE}..{TARGET}"
    head = head if head is not None else TARGET
    lines = [
        f"=== job {JOB} : Advance the signal "
        "deployment (signal advance)",
        "submitted by: gameright-signal-advance   "
        "kind: command",
        f"ADVANCE-BEGIN {begin}",
        f"ADVANCE-TARGET {TARGET}",
        f"ADVANCE-BEFORE {BEFORE}"]
    if fail is not None:
        lines.append(f"ADVANCE-FAIL {fail}")
        lines.append(f"=== job {JOB} failed "
                     "(exit code 1)")
        return "\n".join(lines) + "\n"
    lines += [
        f"ADVANCE-PULL {pull}",
        "the schema stands adopted: form f3912abc1234, "
        "204 statements, adopted 2027-01-01 00:00:10 "
        "— the standing record agrees with the "
        "deployed code",
        "ADVANCE-ADOPT ok",
        f"ADVANCE-LISTENER pid=4242 started={started}",
        f"ADVANCE-STATE {state}",
        f"ADVANCE-HEAD {head}",
        "ADVANCE-DONE",
        f"=== job {JOB} succeeded (exit code 0)",
    ]
    return "\n".join(lines) + "\n"


def _client_output(code=0):
    verdict = "succeeded" if code == 0 else "failed"
    return (f"{JOB}\njob {JOB}: {verdict} "
            f"(exit code {code}, "
            "2027-01-01T00:00:01-06:00 -> "
            "2027-01-01T00:00:30-06:00)\n")


class AdvanceCommandTests(unittest.TestCase):
    """GR #3036's specimens: the deployment advance
    judged at its queue seam — the client's verdict
    line for the job's standing, the job's own log
    for the act's evidence, each refusal naming its
    step, and the #3013 specimen (a listener
    predating the act) refused at the proof."""

    def _advance(self, log, code=0):
        captured = {}

        def fake_job(client, by, title, command,
                     timeout_min, wait_timeout):
            captured["command"] = command
            captured["client"] = client
            return code, _client_output(code)

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(
                    advance_mod, "_queue_client",
                    return_value="/fake/laptop-queue.py"), \
                mock.patch.object(
                    advance_mod, "_run_queue_job",
                    side_effect=fake_job), \
                mock.patch.object(
                    advance_mod, "_read_job_log",
                    return_value=log):
            code_out, out = _run(
                ["signal", "advance", "--ref", "abc1234"],
                Path(tmp) / "logs")
        return code_out, out, captured

    def test_clean_advance_renders_the_proof(self):
        code, out, captured = self._advance(_log())
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn(f"advanced to {TARGET[:12]}", out)
        self.assertIn(f"{BEFORE[:12]}..{TARGET[:12]}", out)
        self.assertIn("the schema stands adopted", out)
        self.assertIn("pid 4242", out)
        self.assertIn("HTTP 200, 260697 bytes in "
                      "0.912s", out)
        self.assertIn(f"queue job {JOB}", out)
        command = captured["command"]
        order = [command.index(marker) for marker in (
            "git fetch origin", "ADVANCE-TARGET",
            "adopt-schema", "Stop-ScheduledTask",
            "Get-NetTCPConnection", "ADVANCE-DONE")]
        self.assertEqual(order, sorted(order), command)

    def test_dirty_tree_refuses_at_the_pull(self):
        code, out, _ = self._advance(_log(
            fail="pull -- the deployment checkout "
                 "stands dirty; the act never cleans it"),
            code=1)
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the pull step", out)
        self.assertIn("stands dirty", out)
        self.assertNotIn("RESULT PASS", out)

    def test_unresolvable_ref_refuses_at_the_pull(self):
        code, out, _ = self._advance(_log(
            fail="pull -- the named ref does not "
                 "resolve in the checkout"), code=1)
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the pull step", out)
        self.assertIn("does not resolve", out)

    def test_apply_failure_stops_before_the_restart(self):
        code, out, _ = self._advance(_log(
            fail="apply -- the schema adoption did not "
                 "stand; the serve was not restarted"),
            code=1)
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the apply step", out)
        self.assertIn("was not restarted", out)
        self.assertNotIn("listener stands", out)

    def test_no_listener_fails_at_the_proof(self):
        code, out, _ = self._advance(_log(
            fail="proof -- no listener stands on the "
                 "port after the restart"), code=1)
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the proof step", out)
        self.assertIn("no listener stands", out)

    def test_stale_listener_refuses_the_proof(self):
        """The #3013 specimen: the job reports its
        markers whole, but the listener's start
        predates the act's own start — the restart
        did not take, and the proof refuses it
        however the checkout reads."""
        code, out, _ = self._advance(_log(
            started="2026-12-31T23:59:00.0000000-06:00"))
        self.assertEqual(code, 1, out)
        self.assertIn("the proof refuses the standing "
                      "listener", out)
        self.assertNotIn("RESULT PASS", out)

    def test_head_mismatch_refuses_the_proof(self):
        code, out, _ = self._advance(
            _log(head="c" * 40))
        self.assertEqual(code, 1, out)
        self.assertIn("the proof refuses the head", out)

    def test_state_refusal_fails_the_proof(self):
        code, out, _ = self._advance(
            _log(state="000 0 60.001"))
        self.assertEqual(code, 1, out)
        self.assertIn("the proof refuses the /state "
                      "read", out)

    def test_already_current_renders_the_reapplication(self):
        code, out, _ = self._advance(
            _log(pull=f"{TARGET}..{TARGET}"))
        self.assertEqual(code, 0, out)
        self.assertIn("already stood at", out)
        self.assertIn("re-applied", out)

    def test_unreadable_log_leaves_the_advance_unjudged(self):
        """The evidence discipline: the job stands
        submitted and its wait answered, but its log
        — the act's only evidence — cannot be read,
        so no verdict is rendered from the client's
        line alone."""
        code, out, _ = self._advance(None)
        self.assertEqual(code, 1, out)
        self.assertIn("the advance's evidence does "
                      "not stand", out)
        self.assertNotIn("RESULT PASS", out)

    def test_job_that_never_began_is_not_judged(self):
        code, out, _ = self._advance(
            "=== job header only, the runner died "
            "before the command\n", code=1)
        self.assertEqual(code, 1, out)
        self.assertIn("did not reach the act", out)

    def test_no_queue_client_refuses_before_submission(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(
                    advance_mod, "_queue_client",
                    return_value=None), \
                mock.patch.object(
                    advance_mod, "_run_queue_job",
                ) as seam:
            code, out = _run(
                ["signal", "advance", "--ref", "abc1234"],
                Path(tmp) / "logs")
        self.assertEqual(code, 1, out)
        self.assertIn("no laptop queue client stands",
                      out)
        seam.assert_not_called()

    def test_ref_form_refused_before_submission(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(
                    advance_mod, "_run_queue_job",
                ) as seam:
            code, out = _run(
                ["signal", "advance", "--ref",
                 "main'; evil"], Path(tmp) / "logs")
        self.assertEqual(code, 1, out)
        self.assertIn("does not stand in the form a "
                      "ref stands in", out)
        seam.assert_not_called()


if __name__ == "__main__":
    unittest.main()
