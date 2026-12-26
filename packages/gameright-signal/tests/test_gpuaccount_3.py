from gpuaccountkit import *  # noqa: F401,F403
import unittest
from gpuaccountkit import W0, W1


class TestGpuAccountCli(unittest.TestCase):
    """The read through the real CLI surface: a fixture journal
    on disk, the command by its argv, the account in the output."""

    def test_cli_renders_the_account(self):
        import io
        import tempfile
        from pathlib import Path

        from gameright.core import cli
        from gameright.signal.envelope import make_event
        from gameright.signal.journal import open_journal

        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "journal.db"
            journal = open_journal(str(path))

            def pub(kind, at, **refs):
                journal.append(make_event(
                    kind, occurred_at=at, observed_at=at + 5,
                    source_key="queue:poller", provenance="observed",
                    refs=refs))

            pub("gpu.job_queued", W0, job_id="j1", job_title="the work",
                job_class="productive", issue="DepthDriver#1")
            pub("gpu.job_started", W0 + 100, job_id="j1",
                job_title="the work", job_class="productive",
                issue="DepthDriver#1")
            pub("gpu.job_finished", W0 + 700, job_id="j1",
                job_title="the work", job_class="productive",
                issue="DepthDriver#1", result_status="succeeded",
                exit_code=0)
            journal.close()
            stream = io.StringIO()
            code = cli.main(
                ["signal", "gpu-account", "--journal", str(path),
                 "--from", str(int(W0)), "--to", str(int(W1))],
                stream=stream, log_root=Path(td))
            out = stream.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("productive: 600s", out)
            self.assertIn("RESULT PASS", out)


if __name__ == "__main__":
    unittest.main()
