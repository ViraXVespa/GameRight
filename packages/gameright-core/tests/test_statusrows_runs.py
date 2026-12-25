from statusrowskit import *  # noqa: F401,F403
import io
import unittest
from types import SimpleNamespace
from gameright.core import definitions, found, mcp, statusrows
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from statusrowskit import CODEMAP, FakeGh, check_tree, issue, make_tree, patched, record_body, run_check


class RunTests(unittest.TestCase):
    def test_a_clean_sweep_passes(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={
                "acme/widgets": [
                    issue(1, body=record_body(),
                          labels=["row:core-store-flow"]),
                    issue(2, body="ordinary"),
                ],
                "acme/gadgets": [issue(3, body="Row: none — programme\n")],
            },
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(found.fields["in_scope"], 2)

    def test_drift_is_named_with_its_issue(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={
                "acme/widgets": [
                    issue(9, body=record_body(), labels=["row:cli"])
                ],
                "acme/gadgets": [],
            },
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "drifted")
        self.assertTrue(
            any("#9" in line and "disagree" in line
                for line in found.lines)
        )

    def test_an_unread_board_fails_unverified(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [], "acme/gadgets": None},
            codemaps={"acme/widgets": CODEMAP},
        )
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertTrue(
            any("unverified" in line for line in found.lines)
        )

    def test_a_board_without_a_codemap_names_its_vocabulary_absent(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={
                "acme/widgets": [
                    issue(1, body=record_body("core-store"),
                          labels=["row:core-store"])
                ],
                "acme/gadgets": [],
            },
            codemaps={},
            design_listings={"acme/widgets": ["routes.yaml"]},
        )
        found, section = run_check(root, gh)
        widgets = section["repos"][0]
        self.assertEqual(widgets["vocabulary"], "absent")
        self.assertEqual(found.fields["undeclared"], 0)
        self.assertEqual(section["state"], "clean")

    def test_a_bad_config_refuses_in_plain_words(self):
        tmp, root = make_tree(
            {"design/status.yaml": "nonsense: [unclosed\n"}
        )
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(section)
        self.assertTrue(
            any("did not run" in line for line in found.lines)
        )

    def test_an_empty_pool_refuses_in_plain_words(self):
        tmp, root = make_tree({"design/status.yaml": "mode: rolling\n"})
        self.addCleanup(tmp.cleanup)
        found, _section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-repos")

    def test_the_run_writes_nothing_and_moves_no_watermark(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [], "acme/gadgets": []},
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        found, _section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            sorted(p.name for p in root.rglob("*") if p.is_file()),
            ["status.yaml"],
        )
        self.assertFalse(
            (root / "design" / "status-watermarks.json").exists()
        )


class HandlerTests(unittest.TestCase):
    def dispatch(self, args, gh):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "rows-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        gh_patch, path_patch = patched(gh)
        with gh_patch, path_patch:
            status, fields = statusrows.rows_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(root="", requester="", repo=None)
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_handler_dispatch_and_mcp_classification(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [], "acme/gadgets": []},
            codemaps={"acme/widgets": CODEMAP, "acme/gadgets": CODEMAP},
        )
        status, fields, _lines = self.dispatch(
            self.base_args(root=str(root), requester="hub"), gh
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clean")
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "rows-check")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
