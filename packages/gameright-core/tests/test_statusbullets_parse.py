from statusbulletskit import *  # noqa: F401,F403
import io
import unittest
from types import SimpleNamespace
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core import statusbullets
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusbullets import build_brief, parse_completed_work, parse_receipts
from statusbulletskit import CHECKPOINT, RECEIPTS_WIDGETS, full_tree, make_tree


class ParseTests(unittest.TestCase):
    def test_completed_work_lifts_only_its_block(self):
        entries, problem = parse_completed_work(CHECKPOINT)
        self.assertEqual(problem, "")
        self.assertEqual(entries, [
            ("widgets", "Landed the sprocket rework"),
            ("sprockets", "Shipped the sprocket catalogue"),
        ])

    def test_completed_work_absent_block_is_a_problem(self):
        entries, problem = parse_completed_work("# Checkpoint\n\nProse.\n")
        self.assertEqual(entries, [])
        self.assertIn("no Completed Work block", problem)

    def test_completed_work_malformed_line_is_a_problem(self):
        text = (
            "## Completed Work (machine-lifted — x)\n"
            "not an entry\n"
        )
        entries, problem = parse_completed_work(text)
        self.assertEqual(entries, [])
        self.assertIn("not an entry", problem)

    def test_completed_work_empty_block_is_a_problem(self):
        text = "## Completed Work (machine-lifted — x)\n\n## Next\n"
        entries, problem = parse_completed_work(text)
        self.assertEqual(entries, [])
        self.assertIn("names no entries", problem)

    def test_receipts_paragraphs(self):
        items = parse_receipts(RECEIPTS_WIDGETS)
        self.assertEqual(len(items), 2)
        self.assertTrue(items[0].startswith("The widgets desk shipped"))
        # A heading-only block is furniture, not a receipt.
        items = parse_receipts("# Desk receipts\n\nA real receipt.\n")
        self.assertEqual(items, ["A real receipt."])
        # Multi-line paragraphs collapse to one line.
        items = parse_receipts("line one\nline two\n")
        self.assertEqual(items, ["line one line two"])


class ConfigTests(unittest.TestCase):
    def test_receipts_layer_like_claims(self):
        tmp, root = make_tree({
            "design/status.yaml": """\
receipts:
  - top-batch.md
requesters:
  hub:
    repos:
      - acme/widgets
    receipts:
      - hub-batch.md
  plain:
    repos:
      - acme/widgets
""",
        })
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        hub = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(hub.receipts, ["hub-batch.md"])
        plain = statuspacket.resolve_watch(config, "plain", None, "")
        self.assertEqual(plain.receipts, ["top-batch.md"])

    def test_receipts_bad_shape_is_a_plain_words_problem(self):
        tmp, root = make_tree({
            "design/status.yaml": "receipts: just-a-string\n",
        })
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(any("receipts" in p for p in problems))


class HandlerAndMcpTests(unittest.TestCase):
    def test_handler_dispatch(self):
        tmp, root = full_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "bullets-gather")
        args = SimpleNamespace(root=str(root), requester="hub", repo=[])
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusbullets.bullets_gather(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["items"], 12)
        self.assertTrue(any("draft brief" in line for line in out.buffered))

    def test_mcp_classification_is_read(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "bullets-gather")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
