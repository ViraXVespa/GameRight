from __future__ import annotations
from domainrelaykit import *  # noqa: F401,F403
import threading
import unittest
from pathlib import Path
from domainrelaykit import DESK, SEAT


class DomainRelayPostgres_part3:
    def test_relay_calls_dispatch_through_the_cli(self):
        # The registered pair driven by its argv, end to
        # end: the ask hangs as its own second half, the
        # desk's answer call wakes it, and the answer
        # stands in the ask call's own output as its
        # return — the Author's refinement, proved at the
        # surface a worker actually fires.
        import io
        import tempfile

        from gameright.core import cli

        log_root = Path(tempfile.mkdtemp(prefix="relay-cli-"))

        def run(argv):
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=log_root)
            return code, stream.getvalue()

        ask_out = {}

        def ask():
            ask_out["result"] = run(
                ["signal", "relay-ask", "--worker", SEAT,
                 "--target", DESK, "--message", "which door carries this?",
                 "--dsn", self.dsn])

        thread = threading.Thread(target=ask)
        thread.start()
        # The ask stands parked before the answer is
        # fired: poll the flag, briefly — the test's own
        # patience, not the relay's path.
        import time

        deadline = time.time() + 30
        entry_id = None
        while time.time() < deadline:
            row = self.db.execute(
                "SELECT direction_relay_id FROM workers WHERE id = %s",
                (self.seat,)).fetchone()
            self.db.rollback()
            if row and row[0]:
                entry_id = int(row[0])
                break
            time.sleep(0.1)
        self.assertIsNotNone(entry_id, "the CLI ask never stood parked")
        code, out = run(
            ["signal", "relay-answer", "--worker", DESK,
             "--entry", str(entry_id),
             "--answer", "the signal door — proceed",
             "--dsn", self.dsn])
        self.assertEqual(code, 0, out)
        thread.join(timeout=30)
        self.assertFalse(thread.is_alive(), "the CLI ask never woke")
        code, out = ask_out["result"]
        self.assertEqual(code, 0, out)
        self.assertIn("the signal door — proceed", out)
        self.assertIsNone(self._flag(self.seat))


if __name__ == "__main__":
    unittest.main()
