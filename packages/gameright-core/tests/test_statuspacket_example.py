from statuspacketkit import *  # noqa: F401,F403
import io
import unittest
from gameright.core.doclayout import tree_path
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.contract import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES, Reporter
from gameright.core.registry import Context, Registry
from statuspacketkit import CONFIG, FakeGh, clean_gh, make_tree, read_state, run_packet


class ConfigExampleTests(unittest.TestCase):
    """Issue #170: the config schema must be discoverable from the
    shipped surface, and the worked example must never rot against
    the parser. One copy lives in statuspacket.CONFIG_EXAMPLE;
    `status about` prints it and docs/status.md carries it, and
    these tests pin all three to each other and to load_config."""

    def test_example_parses_to_the_documented_structure(self):
        tmp, root = make_tree(
            {"design/status.yaml": statuspacket.CONFIG_EXAMPLE}
        )
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        # The example declares no top-level mode (its line paid
        # for rows-check's about entry, issue #522); the watch
        # still resolves to the rolling default below.
        self.assertEqual(config.mode, "")
        # The example declares no top-level read either (its
        # line paid for orient's about entry, issue #615);
        # either level may declare it, stated in words on
        # the about output's requesters line (the read key's
        # own line paid for the pr-verify entry, issue
        # #729), and the watch below resolves to the
        # checkout default.
        self.assertEqual(config.read, "")
        self.assertEqual(config.read_repos, {})
        # The example declares no top-level repos either
        # (its line paid for claim's about entry, issue
        # #681); the default pool's shape is stated in
        # words on the about output's requesters line
        # (the repos key's own line paid for the
        # closure-sweep entry, issue #638), and an
        # unconfigured requester below watches the empty
        # default pool the example leaves.
        self.assertEqual(config.repos, [])
        # The example carries one profile (its second,
        # gadget-watch, paid for the signal command's
        # about entry, issue #526); that a tree may carry
        # several profiles is stated in words on the
        # about output's requesters line.
        self.assertEqual(list(config.requesters), ["hub"])
        hub = config.requesters["hub"]
        self.assertEqual(hub.mode, "")
        # The example's hub profile declares no repos
        # either (its repos line paid for pr-sweep's
        # about entry, issue #838); a profile's pool —
        # a flow list standing on a single line — is
        # stated in words on the about output's
        # requesters line and carried in full by the
        # manual's worked config, and the watch below
        # resolves to the empty pool it leaves.
        self.assertEqual(hub.repos, [])
        # The example declares no checkouts (its block
        # paid for verify-check's about entry, issue
        # #526 slice 4); the checkouts: shape is stated
        # in words on the about output's checkouts line.
        self.assertEqual(config.checkouts, {})
        watch = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(watch.mode, "rolling")
        self.assertEqual(watch.repos, hub.repos)
        self.assertEqual(watch.read_for("acme/widgets"), "checkout")
        # An unconfigured requester name watches the
        # default pool under the same defaults — the
        # pool the example leaves empty (see above).
        watch = statuspacket.resolve_watch(config, "gadget-watch", None, "")
        self.assertEqual(watch.mode, "rolling")
        self.assertEqual(watch.repos, [])
        self.assertEqual(watch.read_for("acme/widgets"), "checkout")

    def test_about_prints_the_example_and_the_key_lines(self):
        # The example stands in the listing's whole form (issue
        # #2722: the default serves the index, the example behind
        # --all); this specimen's subject is that form, read whole.
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "about")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, SimpleNamespace(all=True), out, registry)
        status, _fields = definitions.about(ctx)
        self.assertEqual(status, "INFO")
        text = "\n".join(out.buffered)
        self.assertIn(statuspacket.CONFIG_EXAMPLE.strip(), text)
        # The checkouts key's explanation rides the
        # requesters line as a clause (its dedicated
        # line paid for the merged meeting of the
        # receipts-draft and scripture-check entries,
        # issues #677 and #675; the manual carries the
        # checkouts shape in full). The mode key's
        # explanation rides the read line the same
        # way (its dedicated line paid for the
        # friction-scrape entry, issue #639; the
        # manual carries the mode's shape in full),
        # and the repos key's explanation rides the
        # requesters line the same way (its
        # dedicated line paid for the closure-sweep
        # entry, issue #638; the manual carries the
        # pool's shape in full). The read key's
        # explanation now rides the requesters line
        # too (its dedicated line paid for the
        # pr-verify entry, issue #729; the manual
        # carries the read shape in full), so the
        # requesters line is the one key line the
        # about output still carries.
        for key in ("requesters",):
            self.assertTrue(
                any(line.startswith(f"{key} —") for line in out.buffered),
                f"about output explains {key}",
            )
        self.assertTrue(
            any(
                "read: checkout (the default)" in line
                for line in out.buffered
            ),
            "about output states the read key's point in words",
        )
        self.assertTrue(
            any(
                "rolling keeps one status-packet.json" in line
                for line in out.buffered
            ),
            "about output states the mode key's point in words",
        )
        self.assertTrue(
            any(
                "repos: names the default pool" in line
                for line in out.buffered
            ),
            "about output states the repos key's point in words",
        )
        # The whole about output must fit the contract's stdout
        # budget: a block that overflowed would be silently
        # truncated in the field, example and all.
        self.assertLessEqual(len(out.buffered), DEFAULT_MAX_LINES)
        self.assertLessEqual(
            sum(len(line.encode("utf-8")) + 1 for line in out.buffered),
            DEFAULT_MAX_BYTES,
        )

    def test_docs_carry_the_same_example(self):
        docs = (
            Path(__file__).resolve().parents[3] / "docs" / "status" / "configuring-the-watch.md"
        ).read_text(encoding="utf-8")
        blocks = [
            part.split("```", 1)[0].strip()
            for part in docs.split("```yaml")[1:]
        ]
        self.assertIn(statuspacket.CONFIG_EXAMPLE.strip(), blocks)
