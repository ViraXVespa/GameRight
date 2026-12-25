from statusmechanismkit import *  # noqa: F401,F403
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, found, mcp, platformfact, statusmechanism, statuspacket, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from gameright.core.statusmechanism import (
    compute_section,
    extract_references,
    parse_next_steps,
    resolve_references,
    run_mechanism_check,
)
from statusmechanismkit import CONFIG, FakeGh, NOW, QUEUE_LIVE, WORKERS_LIVE, check_tree, fake_substrates, patched, pr, run_check


class StandaloneTests(unittest.TestCase):
    def test_sound_passes_and_writes_nothing(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        state = root / "design" / "status-watermarks.json"
        state.write_text('{"version": 2, "watermarks": {}}\n', encoding="utf-8")
        before = state.read_bytes()
        gh = FakeGh(prs={"acme/widgets": [pr(10)]})
        subs = fake_substrates(
            {"queue-status": QUEUE_LIVE[1:], "worker-list": WORKERS_LIVE[1:]}
        )
        found, section = run_check(root, gh, subs)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(state.read_bytes(), before)
        self.assertFalse((root / "status-packet.json").exists())

    def test_bare_step_fails(self):
        tmp, root = check_tree(
            checkpoint="# C\n\n## P\nNext step: keep going.\n"
        )
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        self.assertEqual(found.fields["problems"], 1)

    def test_spent_reference_fails_through_the_probe(self):
        tmp, root = check_tree(
            checkpoint="# C\n\n## P\nNext step: advancing PR #10.\n"
        )
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            views={
                ("pr", "acme/widgets", 10): {
                    "state": "MERGED",
                    "mergedAt": "2026-01-15T00:00:00Z",
                }
            }
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "spent"
        )

    def test_no_steps_fails_as_its_named_state(self):
        tmp, root = check_tree(checkpoint="# C\n\nNothing here.\n")
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "no-steps")

    def test_no_checkpoint_configured_refuses(self):
        config = CONFIG.replace("    checkpoint: checkpoint.md\n", "")
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-checkpoint")
        self.assertIsNone(section)

    def test_missing_checkpoint_file_refuses(self):
        tmp, root = check_tree(checkpoint=None)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "checkpoint-missing")
        self.assertIsNone(section)

    def test_a_real_substrate_command_runs(self):
        tmp, root = check_tree(
            checkpoint="# C\n\n## P\nNext step: laptop-queue jobs carry it.\n",
        )
        self.addCleanup(tmp.cleanup)
        script = root / "queue_status.py"
        script.write_text(
            "print('pending: 2 file(s)')\nprint('running: 1 file(s)')\n",
            encoding="utf-8",
        )
        config = CONFIG.replace(
            "queue: queue-status", f"queue: {sys.executable} {script}"
        )
        (root / "design" / "status.yaml").write_text(
            config, encoding="utf-8"
        )
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            found, section = run_mechanism_check(
                root, requester="hub", now=NOW
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            section["steps"][0]["references"][0]["verdict"], "live"
        )

    def test_handler_dispatch_and_mcp_classification(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "mechanism-check")
        self.assertFalse(mcp.command_writes(command, {}))
        args = SimpleNamespace(root=str(root), requester="hub", repo=None)
        stream = io.StringIO()
        ctx = Context(command, args, Reporter(stream), registry)
        subs = fake_substrates(
            {"queue-status": QUEUE_LIVE[1:], "worker-list": WORKERS_LIVE[1:]}
        )
        gh_patch, path_patch, pypi_patch = patched(FakeGh(prs={"acme/widgets": [pr(10)]}))
        with gh_patch, path_patch, pypi_patch, subs:
            status, fields = statusmechanism.mechanism_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")


class SubstrateSplitPlatformTests(unittest.TestCase):
    """Issue #946: a declared substrate command is split
    with the platform's grammar — under the Windows
    grammar a backslash path argument arrives intact."""

    def test_a_backslash_argument_arrives_intact_on_windows(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = root / "echo_arg.py"
            script.write_text(
                "import sys\nprint(sys.argv[1])\n", encoding="utf-8")
            command = (
                f'{sys.executable} {script} "C:\\queue\\status.py"')
            with mock.patch.object(
                    platformfact, "detect_platform", lambda: "windows"):
                output, problem = statusmechanism._substrate_output(
                    command, root)
            self.assertEqual(problem, "")
            self.assertEqual(output.strip(), "C:\\queue\\status.py")
