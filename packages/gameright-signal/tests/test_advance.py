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


def _record(begin="2027-01-01T00:00:00.0000000-06:00",
            started="2027-01-01T00:00:20.0000000-06:00",
            pull=None, head=None, state="200 260697 0.912",
            fail=None):
    """One queue record in the client's own shape: the
    job id, the wait's verdict line, and the log tail
    carrying the act's marker lines."""
    pull = pull if pull is not None else f"{BEFORE}..{TARGET}"
    head = head if head is not None else TARGET
    lines = [JOB,
             f"job {JOB}: succeeded (exit code 0)",
             "--- log tail (200) ---",
             f"ADVANCE-BEGIN {begin}",
             f"ADVANCE-TARGET {TARGET}",
             f"ADVANCE-BEFORE {BEFORE}"]
    if fail is not None:
        lines.append(f"ADVANCE-FAIL {fail}")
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
    ]
    return "\n".join(lines) + "\n"


class AdvanceCommandTests(unittest.TestCase):
    """GR #3036's specimens: the deployment advance
    judged at its queue seam — the verdict rendered
    from the job's own marker lines, each refusal
    naming its step, and the #3013 specimen (a
    listener predating the act) refused at the
    proof."""

    def _advance(self, output, argv=()):
        captured = {}

        def fake_job(client, by, title, command,
                     timeout_min, wait_timeout, tail):
            captured["command"] = command
            captured["client"] = client
            return 0, output

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(
                    advance_mod, "_queue_client",
                    return_value="/fake/laptop-queue.py"), \
                mock.patch.object(
                    advance_mod, "_run_queue_job",
                    side_effect=fake_job):
            code, out = _run(
                ["signal", "advance", "--ref", "abc1234",
                 *argv], Path(tmp) / "logs")
        return code, out, captured

    def test_clean_advance_renders_the_proof(self):
        code, out, captured = self._advance(_record())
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
        code, out, _ = self._advance(_record(
            fail="pull -- the deployment checkout "
                 "stands dirty; the act never cleans it"))
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the pull step", out)
        self.assertIn("stands dirty", out)
        self.assertNotIn("RESULT PASS", out)

    def test_unresolvable_ref_refuses_at_the_pull(self):
        code, out, _ = self._advance(_record(
            fail="pull -- the named ref does not "
                 "resolve in the checkout"))
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the pull step", out)
        self.assertIn("does not resolve", out)

    def test_apply_failure_stops_before_the_restart(self):
        code, out, _ = self._advance(_record(
            fail="apply -- the schema adoption did not "
                 "stand; the serve was not restarted"))
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the apply step", out)
        self.assertIn("was not restarted", out)
        self.assertNotIn("listener stands", out)

    def test_no_listener_fails_at_the_proof(self):
        code, out, _ = self._advance(_record(
            fail="proof -- no listener stands on the "
                 "port after the restart"))
        self.assertEqual(code, 1, out)
        self.assertIn("stopped at the proof step", out)
        self.assertIn("no listener stands", out)

    def test_stale_listener_refuses_the_proof(self):
        """The #3013 specimen: the job reports its
        markers whole, but the listener's start
        predates the act's own start — the restart
        did not take, and the proof refuses it
        however the checkout reads."""
        code, out, _ = self._advance(_record(
            started="2026-12-31T23:59:00.0000000-06:00"))
        self.assertEqual(code, 1, out)
        self.assertIn("the proof refuses the standing "
                      "listener", out)
        self.assertNotIn("RESULT PASS", out)

    def test_head_mismatch_refuses_the_proof(self):
        code, out, _ = self._advance(
            _record(head="c" * 40))
        self.assertEqual(code, 1, out)
        self.assertIn("the proof refuses the head", out)

    def test_state_refusal_fails_the_proof(self):
        code, out, _ = self._advance(
            _record(state="000 0 60.001"))
        self.assertEqual(code, 1, out)
        self.assertIn("the proof refuses the /state "
                      "read", out)

    def test_already_current_renders_the_reapplication(self):
        code, out, _ = self._advance(
            _record(pull=f"{TARGET}..{TARGET}"))
        self.assertEqual(code, 0, out)
        self.assertIn("already stood at", out)
        self.assertIn("re-applied", out)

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
