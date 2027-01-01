from statuspacketkit import *  # noqa: F401,F403
import io
import unittest
from gameright.core.doclayout import tree_path
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.contract import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES, Reporter
from gameright.core.statuspacket import treecheck
from gameright.core.registry import Context, Registry
from statuspacketkit import CONFIG, FakeGh, clean_gh, make_tree, read_state, run_packet


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(self.tmp.cleanup)

    def test_profile_selects_its_pool_and_mode(self):
        found, packet = run_packet(self.root, clean_gh(), requester="hub")
        self.assertEqual([s["repo"] for s in packet["repos"]], ["acme/widgets"])
        self.assertEqual(packet["mode"], "archive")
        self.assertTrue((self.root / "status-packets").is_dir())
        self.assertEqual(found.fields["mode"], "archive")

    def test_default_requester_uses_the_default_pool(self):
        _found, packet = run_packet(self.root, clean_gh())
        self.assertEqual(
            [s["repo"] for s in packet["repos"]], ["acme/default-pool"]
        )
        self.assertEqual(packet["mode"], "rolling")

    def test_unconfigured_requester_uses_default_pool_own_watermark(self):
        _found, packet = run_packet(self.root, clean_gh(), requester="newbie")
        self.assertEqual(
            [s["repo"] for s in packet["repos"]], ["acme/default-pool"]
        )
        marks = read_state(self.root)
        self.assertIn("acme/default-pool", marks["newbie"])

    def test_repo_override_beats_the_profile(self):
        gh = FakeGh(issues={"acme/other": []}, prs={"acme/other": []})
        _found, packet = run_packet(
            self.root, gh, requester="hub", repos_override=["acme/other"]
        )
        self.assertEqual([s["repo"] for s in packet["repos"]], ["acme/other"])

    def test_bad_config_refuses_before_any_write(self):
        tmp, root = make_tree({"design/status.yaml": "mode: banana\n"})
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(root, clean_gh(), repos_override=["acme/widgets"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(packet)
        self.assertFalse((root / "status-packet.json").exists())

    def test_empty_pool_refuses(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-repos")
        self.assertIsNone(packet)
        self.assertFalse((root / "status-packet.json").exists())

    def test_corrupt_state_refuses(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        (root / "design").mkdir()
        (tree_path(root, "design/status-watermarks.json")).write_text(
            "{not json", encoding="utf-8"
        )
        found, packet = run_packet(root, clean_gh(), repos_override=["acme/widgets"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-state")
        self.assertIsNone(packet)


class SignalSettingTests(unittest.TestCase):
    """The signal gate's declared mode (issue #526): the
    `signal:` setting parses at both levels, layers like
    the gates path, and refuses shapes it cannot read —
    an unreadable mode must never default to binding."""

    def load(self, text):
        tmp, root = make_tree({"design/status.yaml": text})
        self.addCleanup(tmp.cleanup)
        return statuspacket.load_config(root)

    def test_undeclared_mode_stays_undeclared(self):
        config, problems = self.load("repos:\n  - acme/widgets\n")
        self.assertEqual(problems, [])
        self.assertEqual(config.signal_mode, "")
        watch = statuspacket.resolve_watch(config, "default", None, "")
        self.assertEqual(watch.signal_mode, "")

    def test_top_level_mode_resolves(self):
        config, problems = self.load(
            "signal:\n  mode: binding\nrepos:\n  - acme/widgets\n"
        )
        self.assertEqual(problems, [])
        self.assertEqual(config.signal_mode, "binding")
        watch = statuspacket.resolve_watch(config, "default", None, "")
        self.assertEqual(watch.signal_mode, "binding")

    def test_profile_mode_wins_over_top_level(self):
        config, problems = self.load(
            "signal:\n  mode: binding\n"
            "requesters:\n  hub:\n    signal:\n      mode: shadow\n"
        )
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(watch.signal_mode, "shadow")
        watch = statuspacket.resolve_watch(config, "default", None, "")
        self.assertEqual(watch.signal_mode, "binding")

    def test_unknown_mode_word_is_a_problem(self):
        _config, problems = self.load("signal:\n  mode: loud\n")
        self.assertTrue(
            any("signal" in p and "loud" in p for p in problems),
            problems,
        )

    def test_scalar_signal_is_a_problem(self):
        _config, problems = self.load("signal: binding\n")
        self.assertTrue(any("signal" in p for p in problems), problems)

    def test_unknown_signal_key_is_a_problem(self):
        _config, problems = self.load("signal:\n  force: yes\n")
        self.assertTrue(any("force" in p for p in problems), problems)




class HandlerAndMcpTests(unittest.TestCase):
    def test_handler_dispatch(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "packet")

        args = SimpleNamespace(
            root=str(root), requester="", repo=["acme/widgets"],
            mode="", dry_run=True,
        )
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        # The tree seam stands at None (GR #3038): this specimen's
        # subject is the dispatch, and its world carries no coupled
        # tree — the gate's own specimens are test_statuspacket_treecheck's.
        with mock.patch.object(found, "_gh", clean_gh()), mock.patch.object(
            statuspacket.ghseam, "_gh_on_path", lambda: True
        ), mock.patch.object(treecheck, "_code_tree", lambda: None):
            status, fields = statuspacket.packet(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["repos"], 1)
        self.assertTrue(any("acme/widgets" in line for line in out.buffered))

    def test_mcp_classification(self):
        registry = Registry()
        definitions.register(registry)
        packet_cmd = registry.get("status", "packet")
        about_cmd = registry.get("status", "about")
        self.assertTrue(mcp.command_writes(packet_cmd, {}))
        self.assertFalse(mcp.command_writes(packet_cmd, {"dry_run": True}))
        self.assertFalse(mcp.command_writes(about_cmd, {}))
