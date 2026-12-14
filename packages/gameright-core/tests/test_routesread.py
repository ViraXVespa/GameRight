"""The ``doc routes`` read (issue #557, slice S1): the
handler over fixture trees — render a tree's declared routes
and profiles, classify a described agent against the presets,
refuse broken declarations and partial answers in plain
words, and never classify over an absent declaration. The
model and grammar pins live in test_agentroutes.py.
"""
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import agentroutes as routes_mod
from gameright.core.cli import build_parser
from gameright.core.contract import Reporter
from gameright.core.mcp import ACCESS
from gameright.core.registry import Context, load_registry
DECLARED = """\
boot:
  routes:
    local:
    cloud:
    review-tablet:
      reach: none
      code: emit
      execution: none
      persistence: session
  profiles:
    grok-build:
      route: local
    tablet-reviewer:
      route: review-tablet
    night-reader:
      reach: none
      code: none
      execution: none
      persistence: session
"""

CUSTOM = {"reach": "none", "code": "emit",
          "execution": "none", "persistence": "session"}


def _run(text, **answers):
    """The handler over a fixture tree (text=None: no
    routes.yaml at all). Returns (status, fields, body)."""
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    if text is not None:
        (root / "design").mkdir()
        (root / "design" / "routes.yaml").write_text(text, encoding="utf-8")
    registry = load_registry()
    out = Reporter(io.StringIO())
    args = SimpleNamespace(root=str(root), reach="", code="",
                           execution="", persistence="")
    for key, value in answers.items():
        setattr(args, key, value)
    ctx = Context(registry.get("doc", "routes"), args, out, registry)
    with tmp:
        status, fields = routes_mod.routes(ctx)
    return status, fields, "\n".join(out.buffered)


class HandlerTests(unittest.TestCase):
    def test_the_read_renders_declared_routes_and_profiles(self):
        status, fields, body = _run(DECLARED)
        self.assertEqual(status, "PASS")
        self.assertEqual((fields["routes"], fields["profiles"]), (3, 3))
        self.assertTrue(fields["declared"])
        self.assertIn("local — the Local preset", body)
        self.assertIn("review-tablet — custom route", body)
        self.assertIn("nearest preset Web (differs on execution)", body)
        self.assertIn("grok-build — rides the local route", body)
        self.assertIn("night-reader — its own vector", body)

    def test_trees_without_a_declaration_say_so_plainly(self):
        # No routes.yaml at all, and one whose boot section
        # carries no routes: both an honest "nothing declared".
        for text, named in [
            (None, "no design/routes.yaml"),
            ("boot:\n  agents: AGENTS.md\n", "declares no agent routes"),
        ]:
            with self.subTest(named=named):
                status, fields, body = _run(text)
                self.assertEqual(status, "PASS")
                self.assertFalse(fields["declared"])
                self.assertIn(named, body)

    def test_a_broken_declaration_is_refused_in_plain_words(self):
        status, fields, body = _run(
            DECLARED.replace("reach: none", "reach: sideways"))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "routes-declaration")
        self.assertIn("'sideways'", body)

    def test_classification_names_the_matching_preset(self):
        status, fields, body = _run(
            DECLARED, reach="hosted", code="propose",
            execution="full", persistence="workspace")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["classification"], "cloud")
        self.assertIn("That is the Cloud route, exactly", body)

    def test_classification_with_no_preset_match_is_custom(self):
        status, fields, body = _run(
            DECLARED, reach="local", code="propose",
            execution="full", persistence="workspace")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["classification"], "custom")
        self.assertIn("No preset matches: that is a custom vector", body)
        self.assertIn("Local (differs on code)", body)
        self.assertIn("Cloud (differs on reach)", body)

    def test_classification_can_name_the_trees_own_custom_route(self):
        status, fields, body = _run(DECLARED, **CUSTOM)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["classification"], "custom")
        self.assertIn("'review-tablet'", body)

    def test_partial_answers_classify_nothing(self):
        status, fields, body = _run(DECLARED, reach="local", code="write")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "classification-incomplete")
        self.assertIn("unanswered: execution, persistence", body)

    def test_a_bad_classification_answer_is_refused_in_plain_words(self):
        status, fields, body = _run(
            DECLARED, reach="sideways", code="write",
            execution="full", persistence="workspace")
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "classification-refused")
        self.assertIn("'sideways'", body)


class SurfaceTests(unittest.TestCase):
    def test_the_command_is_registered_and_read_only_over_mcp(self):
        command = load_registry().get("doc", "routes")
        self.assertEqual(command.handler,
                         "gameright.core.agentroutes:routes")
        self.assertEqual(ACCESS["doc routes"], "read")

    def test_the_parser_accepts_bare_and_classifying_invocations(self):
        parser = build_parser(load_registry())
        self.assertIsNone(parser.parse_args(["doc", "routes"]).reach)
        args = parser.parse_args(
            ["doc", "routes", "--reach", "local", "--code", "write",
             "--execution", "full", "--persistence", "workspace"])
        self.assertEqual(args.code, "write")


if __name__ == "__main__":
    unittest.main()
