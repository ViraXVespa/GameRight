from statusdispatchkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, statusdispatch
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusdispatch import (
    parse_citation,
    parse_entry,
    resolve_entry,
    run_dispatch_check,
    run_dispatch_render,
)
from statusdispatchkit import NOW, QUOTE, SOUND_GH, entry_text, write_registry, write_store


class RenderTests(unittest.TestCase):
    def render(self, root, name, text, gh=SOUND_GH):
        path = root / f"{name}.md"
        path.write_text(text, encoding="utf-8")
        with mock.patch.object(statusdispatch.resolve, "_gh_json", gh):
            return run_dispatch_render(path, root, now=NOW)

    def test_a_resolving_entry_renders_quote_first_gloss_labelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = self.render(
                Path(tmp), "the-build", entry_text()
            )
        self.assertEqual(found.status, "PASS")
        self.assertIsNotNone(brief)
        lines = found.lines
        self.assertTrue(lines[0].startswith("“"))
        self.assertIn(QUOTE, lines[0])
        gloss_at = lines.index("Main's gloss — not her words:")
        self.assertLess(0, gloss_at)
        self.assertIn("Build the thing", lines[gloss_at + 1])

    def test_an_unresolved_quote_refuses_before_any_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = self.render(
                Path(tmp),
                "mutated",
                entry_text(quote=QUOTE.replace("new", "old")),
            )
        self.assertEqual(found.status, "FAIL")
        self.assertIsNone(brief)
        self.assertTrue(
            any("render refused" in line for line in found.lines)
        )
        self.assertFalse(
            any("Main's gloss" in line for line in found.lines)
        )

    def test_an_own_direction_entry_renders_labelled_on_its_face(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = self.render(
                Path(tmp),
                "own",
                entry_text(
                    authority="none — main's own direction", quote=None
                ),
            )
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            found.lines[0].startswith(
                "This dispatch carries no ruling of the Author's"
            )
        )

    def test_a_missing_entry_file_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = run_dispatch_render(
                Path(tmp) / "nope.md", Path(tmp), now=NOW
            )
        self.assertEqual(found.status, "FAIL")
        self.assertIsNone(brief)


class HandlerTests(unittest.TestCase):
    def dispatch(self, command_name, handler, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", command_name)
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = handler(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(
            root="", requester="", store="", registry="", entry=""
        )
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_store_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = write_store(root, {"the-build": entry_text()})
            write_registry(root)
            with mock.patch.object(statusdispatch.resolve, "_gh_json", SOUND_GH):
                status, fields, _lines = self.dispatch(
                    "dispatch-check",
                    statusdispatch.dispatch_check,
                    self.base_args(store=str(store)),
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")

    def test_the_configured_dispatch_path_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "dispatch: the-store\n", encoding="utf-8"
            )
            store = root / "the-store"
            store.mkdir()
            (store / "README.md").write_text(
                "# The dispatch store\n", encoding="utf-8"
            )
            (store / "the-build.md").write_text(
                entry_text(), encoding="utf-8"
            )
            write_registry(root)
            with mock.patch.object(statusdispatch.resolve, "_gh_json", SOUND_GH):
                status, fields, _lines = self.dispatch(
                    "dispatch-check",
                    statusdispatch.dispatch_check,
                    self.base_args(root=str(root)),
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["entries"], 1)

    def test_the_render_handler_renders_from_a_store_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = write_store(root, {"the-build": entry_text()})
            entry_path = store / "the-build.md"
            with mock.patch.object(statusdispatch.resolve, "_gh_json", SOUND_GH):
                status, fields, lines = self.dispatch(
                    "dispatch",
                    statusdispatch.dispatch_render,
                    self.base_args(entry=str(entry_path)),
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["authority"], "citation")
        self.assertTrue(any(QUOTE in line for line in lines))


if __name__ == "__main__":
    unittest.main()
