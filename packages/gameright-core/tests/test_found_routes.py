from foundkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
import gameright.core.found as found_module
from gameright.core.found import (
    DEFAULT_CODE_ROOTS,
    RootRefusal,
    _root,
    boot_budgets,
    boot_max,
    code_roots,
    conflicts_with,
    fetch_ban,
    parse_routes,
    read_routes,
    routes_jobs,
    ship_config,
    stray_ok,
    task_owners,
)


class ParseRoutesTests(unittest.TestCase):
    def test_mapping_jobs_parse_as_a_mapping(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs:\n"
            "      pause: design/ui-pause.md\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], {"pause": "design/ui-pause.md"})

    def test_flow_list_parses_as_a_list_not_literal_text(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs: [pause, settings]\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], ["pause", "settings"])

    def test_block_list_parses_as_a_list(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            "    file: design/ui.md\n"
            "    jobs:\n"
            "      - pause\n"
            "      - settings\n"
        )
        self.assertEqual(data["doors"]["ui"]["jobs"], ["pause", "settings"])

    def test_trailing_comment_outside_quotes_is_not_the_scalar(self):
        # Issue #1254: a trailing ` #` outside quotes is not the scalar.
        pair = "depthdriver/smoke/media.py|sound.wav"
        bare = f'checks:\n  diff-drift:\n    allow:\n      - "{pair}"\n'
        marked = bare[:-1] + "  # release-check: allow (deliberate)\n"
        self.assertEqual(parse_routes(marked), parse_routes(bare))
        self.assertEqual(parse_routes(marked)["checks"]["diff-drift"]["allow"], [pair])
        scan = found_module._subset_scan_problem
        self.assertEqual(scan(marked, "prove-rules", lambda s: s[:80]), "")
        kept = parse_routes('title: "PR #1023"\nplain: foo#bar\n')
        self.assertEqual((kept["title"], kept["plain"]), ("PR #1023", "foo#bar"))
        flow = f'allow: ["{pair}"]  # release-check: allow (deliberate)\n'
        self.assertEqual(parse_routes(flow)["allow"], [pair])
        self.assertEqual(scan(flow, "prove-rules", lambda s: s[:80]), "")

    def test_empty_flow_list_is_an_empty_list(self):
        data = parse_routes("doors:\n  ui:\n    jobs: []\n")
        self.assertEqual(data["doors"]["ui"]["jobs"], [])

    def test_double_quoted_scalar_decodes_its_escapes(self):
        # Issue #925: a double-quoted scalar's text is its
        # escapes decoded, as YAML defines — a reader that
        # strips only the outer quotes hands consumers a
        # string the author never wrote.
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            '    run: "python3 -c \\"import sys\\" tail"\n'
        )
        self.assertEqual(
            data["doors"]["ui"]["run"], 'python3 -c "import sys" tail'
        )

    def test_double_quoted_escape_forms(self):
        data = parse_routes(
            "doors:\n"
            "  ui:\n"
            '    backslash: "a\\\\b"\n'
            '    newline: "a\\nb"\n'
            '    hex: "\\x41\\u00e9"\n'
        )
        ui = data["doors"]["ui"]
        self.assertEqual(ui["backslash"], "a\\b")
        self.assertEqual(ui["newline"], "a\nb")
        self.assertEqual(ui["hex"], "Aé")

    def test_single_quoted_scalar_keeps_its_backslashes(self):
        # YAML gives a single-quoted scalar no escapes to
        # decode: what stands between the quotes stands.
        data = parse_routes("doors:\n  ui:\n    run: 'a\\nb'\n")
        self.assertEqual(data["doors"]["ui"]["run"], "a\\nb")

    def test_unnamed_escape_keeps_its_literal_characters(self):
        data = parse_routes('doors:\n  ui:\n    run: "a\\db"\n')
        self.assertEqual(data["doors"]["ui"]["run"], "a\\db")


class RoutesJobsTests(unittest.TestCase):
    def test_mapping_is_fine(self):
        jobs, problem = routes_jobs({"jobs": {"pause": "design/ui-pause.md"}})
        self.assertEqual(jobs, {"pause": "design/ui-pause.md"})
        self.assertEqual(problem, "")

    def test_no_jobs_key_is_fine(self):
        self.assertEqual(routes_jobs({"file": "design/ui.md"}), ({}, ""))
        self.assertEqual(routes_jobs(None), ({}, ""))

    def test_empty_list_is_the_sanctioned_empty(self):
        self.assertEqual(routes_jobs({"jobs": []}), ({}, ""))

    def test_a_list_of_jobs_is_a_problem(self):
        jobs, problem = routes_jobs({"jobs": ["pause", "settings"]})
        self.assertEqual(jobs, {})
        self.assertIn('"jobs" must be a mapping', problem)

    def test_a_scalar_jobs_is_a_problem(self):
        jobs, problem = routes_jobs({"jobs": "pause"})
        self.assertEqual(jobs, {})
        self.assertIn('"jobs" must be a mapping', problem)


class ReadRoutesTests(unittest.TestCase):
    """Round-13 audit F1: read_routes is the honest reader — a file
    that cannot be read or does not parse comes back as a problem,
    never as an empty mapping a caller could mistake for "no
    routes". parse_routes alone returned {} for all of these."""

    def _write(self, td: str, data: bytes) -> Path:
        path = Path(td) / "routes.yaml"
        path.write_bytes(data)
        return path

    def test_valid_routes_read_back(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(
                self._write(td, b"doors:\n  ui:\n    file: design/ui.md\n"))
            self.assertEqual(problem, "")
            self.assertEqual(data["doors"]["ui"]["file"], "design/ui.md")

    def test_unterminated_flow_value_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"doors: [a, b\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_binary_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"\xff\xfe\x00\x01"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_empty_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"# only a comment\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_list_only_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(self._write(td, b"- a\n- b\n"))
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")

    def test_missing_file_is_a_problem_not_a_crash(self):
        with tempfile.TemporaryDirectory() as td:
            data, problem = read_routes(Path(td) / "gone.yaml")
            self.assertIsNone(data)
            self.assertNotEqual(problem, "")
