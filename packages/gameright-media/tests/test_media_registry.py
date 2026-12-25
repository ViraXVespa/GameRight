from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import io
import unittest
from gameright.core import cli, generate  # noqa: E402
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from gameright.core.registry import load_registry  # noqa: E402


class TestRegistryExtensions(unittest.TestCase):
    def test_media_group_and_commands_exist(self):
        registry = load_registry()
        self.assertIn("media", dict(registry.groups()))
        self.assertEqual(
            [c.name for c in registry.commands("media")],
            ["about", "animatic", "audiocheck", "book", "capture-review-media",
             "clip", "composite",
             "frames", "freezescan", "joincheck", "letter", "seqextract", "sfx"],
        )

    def test_frames_help_renders_its_percents(self):
        # Issue #1809's specimen, on the card's own strings: the
        # frames help carries a bare percent, which kept the CLI
        # from starting under Python 3.15 (argparse validates help
        # at parser build) and crashed its display under the
        # standing interpreters. The parser builds and the help
        # renders, the percents reading single.
        import contextlib

        parser = cli.build_parser(load_registry())
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            with self.assertRaises(SystemExit) as caught:
                parser.parse_args(["media", "frames", "--help"])
        self.assertEqual(caught.exception.code, 0)
        rendered = stream.getvalue()
        self.assertIn("25%", rendered)
        self.assertNotIn("25%%", rendered)

    def test_float_and_many_parse(self):
        parser = cli.build_parser(load_registry())
        args = parser.parse_args(
            ["media", "clip", "trim", "a.mp4",
             "--start", "0.5", "--fade", "0.25",
             "--box", "1,2,3,4", "--box", "5,6,7,8"]
        )
        self.assertEqual(args.start, 0.5)
        self.assertIsInstance(args.start, float)
        self.assertEqual(args.inputs, ["a.mp4"])
        self.assertEqual(args.box, ["1,2,3,4", "5,6,7,8"])

    def test_generated_schema_types(self):
        # The roots×actions projection (#524): clip's schema is the
        # media root's `clip` op schema, and clip's own `op`
        # argument rides under its projected key, `clip_op`.
        op_schemas = generate.mcp_op_schemas(load_registry())
        clip = op_schemas["gameright_media"]["clip"]["properties"]
        self.assertEqual(clip["start"]["type"], "number")
        self.assertEqual(clip["inputs"]["type"], "array")
        self.assertEqual(clip["box"]["type"], "array")
        self.assertEqual(clip["clip_op"]["enum"][0], "info")


class TestIsNumberShared(unittest.TestCase):
    """Issue #324: sfx and track carried the same bool-excluding number
    predicate twice; track's definition (with the rationale docstring)
    is the one survivor and sfx imports it."""

    def test_sfx_uses_tracks_definition(self):
        self.assertIs(sfx._is_number, track._is_number)

    def test_edges(self):
        is_number = track._is_number
        for value in (0, 1, -3, 1.5, -0.25, float("nan"), float("inf")):
            self.assertTrue(is_number(value), repr(value))
        # bools are not numbers, and a numeric string is a wrong type,
        # not a coercion — the edges both copies always agreed on.
        for value in (True, False, None, "1e3", "nan", "0x10", "12", [], {}):
            self.assertFalse(is_number(value), repr(value))


if __name__ == "__main__":
    unittest.main()
