from sweepcheckkit import *  # noqa: F401,F403
import io
import unittest
from sweepcheckkit import HandlerFixture


class CliDispatchTests(HandlerFixture):
    """Both commands driven through the CLI's own dispatch:
    the registry carries them, the parser takes their
    arguments, and the contract's RESULT line closes."""

    def dispatch(self, argv):
        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root)
        return code, stream.getvalue()

    def test_read_back_dispatch_passes_on_an_exact_surface(self):
        intended = self.write("intended.md", "one\ntwo\n")
        surface = self.write("surface.md", "one\ntwo\n")
        code, out = self.dispatch(
            ["sweep", "read-back", "--surface", surface,
             "--intended", intended])
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_stale_dispatch_fails_on_a_standing_term(self):
        terms = self.write("terms.txt", "old name\n")
        surface = self.write("surface.md", "the old name stands\n")
        code, out = self.dispatch(
            ["sweep", "stale", "--terms", terms,
             "--surface", surface])
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", out)
        self.assertIn("[old name]", out)


if __name__ == "__main__":
    unittest.main()
