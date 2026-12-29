from statusscripturekit import *  # noqa: F401,F403
import io
import unittest
from types import SimpleNamespace
from gameright.core import definitions, mcp, statusscripture
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from statusscripturekit import DECISIONS_CLEAN, NOTE_1208, _tree, _write


class HandlerTests(unittest.TestCase):
    def _ctx(self, args) -> Context:
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "scripture-check")
        out = Reporter(io.StringIO())
        return Context(command, args, out, registry)

    def test_the_handler_runs_over_named_surfaces(self):
        root = _tree(self)
        _write(root, "memory/2026-12-08.md", NOTE_1208)
        surface = _write(
            root, "open-decisions.md", DECISIONS_CLEAN
        )
        ctx = self._ctx(
            SimpleNamespace(
                surface=[str(surface)], sources=[], requester=""
            )
        )
        status, fields = statusscripture.scripture_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")
        self.assertEqual(fields["verified"], 1)

    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "scripture-check")
        self.assertEqual(
            mcp.ACCESS["status scripture-check"], "read"
        )

    def test_the_about_output_still_fits_its_budget(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "about")
        out = Reporter(io.StringIO())
        ctx = Context(command, SimpleNamespace(), out, registry)
        definitions.about(ctx)
        # The contract budget's line number, copied as a literal:
        # The contract budget's line number, copied as a literal:
        # 42 since record-append's entry raised it on the
        # tree merged with gate-check (issues #1049 and
        # #1043); 41 since gate-check's entry raised it on the
        # combined tree (issue #1043); 40 since source-check's
        # and landing-receipt's entries raised it (issues
        # #1042 and #1041); 38 since the Status Update flow's
        # entries raised it (issue #961); 36 since figures-check's entry
        # raised it (issue #1046; the board-organization actors'
        # entries raised it before, issue #841; the raises are
        # recorded in the about_lines ledger in statuspacket/about.py).
        # 45 since status probe's entry raised it (issue #963);
        # 44 since the seat-span pair's entries raised it
        # (issue #1480).
        # 45 since status probe's entry raised it
        # (issue #963).
        # 46 since stop-check's entry raised it on the
        # tree merged with status probe (issue #1953).
        self.assertLessEqual(len(out.buffered), 46)
        self.assertTrue(
            any("scripture-check" in line for line in out.buffered)
        )


if __name__ == "__main__":
    unittest.main()
