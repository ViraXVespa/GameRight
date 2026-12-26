from __future__ import annotations
from domainshadowkit import *  # noqa: F401,F403
import unittest


class DomainShadowPostgres_part3:
    def test_the_command_reads_the_record_whole(self):
        # The read surface itself: signal assignment-record,
        # invoked through its handler against the standing
        # record, returns both halves in its rendered lines.
        from types import SimpleNamespace

        from gameright.core.registry import load_registry
        from gameright.signal import commands

        registered = load_registry().get("signal", "assignment-record")
        self.assertEqual(registered.id, "signal assignment-record")

        finisher = self._seat("gr-finisher")
        done = self._issue(1960, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        self._grouping(1961, [1962])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        self._wake(consumer)
        ctx = SimpleNamespace(
            args=SimpleNamespace(
                desk=None, limit=50, dsn=self.dsn, deployment=None),
            out=[],
        )
        status, fields = commands.assignment_record_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["ok"])
        self.assertEqual(fields["shadow_rows"], 1)
        self.assertEqual(fields["outcomes"], 1)
        text = "\n".join(ctx.out)
        self.assertIn("standing-draw", text)
        self.assertIn("graded agreement", text)
        self.assertIn("seat.refilled", text)


if __name__ == "__main__":
    unittest.main()
